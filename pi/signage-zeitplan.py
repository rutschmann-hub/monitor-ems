#!/usr/bin/env python3
"""Schaltet das HDMI-Signal nach dem Wochenplan aus der Google-Tabelle an/aus.
Aufruf: signage-zeitplan.py ["Blattname"]  (Standard: Zeitplan; je Pi ein eigenes Blatt, z. B. "Tagesplan Orange")

Blatt: Spalten Tag (Mo..So), an, aus, aktiv (Haken); optional Spalte "Pause (Tage)":
steht dort in Zeile 2 eine Zahl N, ist der Bildschirm ab heute N Tage lang aus (heute zaehlt mit).

Nur Standardbibliothek. Wird jede Minute per systemd-User-Timer gestartet.
- Tabelle hoechstens alle 5 Minuten neu laden, letzten guten Plan lokal speichern.
- Tabelle nicht erreichbar/ungueltig -> gespeicherten Plan nehmen; gibt es keinen -> Bildschirm an.
- Geschaltet wird nur, wenn sich der Zustand aendert (Ist-Zustand aus wlr-randr).
"""
import csv, datetime as dt, io, json, os, subprocess, sys, time, urllib.parse, urllib.request

SHEET = "18vz3J_22zN62QApgEvwpHC7ApmGFECdyMeD27PRRtcc"
BLATT = next((a for a in sys.argv[1:] if not a.startswith("--")), "Zeitplan")  # Blattname je Pi, z. B. "Tagesplan Orange"
URL = f"https://docs.google.com/spreadsheets/d/{SHEET}/gviz/tq?tqx=out:csv&sheet={urllib.parse.quote(BLATT)}"
CACHE = os.path.expanduser("~/.cache/signage-zeitplan/plan.csv")
MAX_AGE = 300
PAUSE_STATE = os.path.expanduser("~/.cache/signage-zeitplan/pause.json")
TAGE = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]


def parse_plan(text):
    """CSV-Text -> (Liste (tag, an, aus, aktiv), Pause-Tage). None, wenn es nicht das Blatt Zeitplan ist."""
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        return None
    head = [c.strip().lower() for c in rows[0]]
    if head[:3] != ["tag", "an", "aus"]:
        return None  # Google liefert bei unbekanntem Blattnamen still das ERSTE Blatt
    ia = head.index("aktiv") if "aktiv" in head else None
    ip = head.index("pause (tage)") if "pause (tage)" in head else None
    plan = []
    for r in rows[1:]:
        r = [c.strip() for c in r] + [""] * len(head)
        if r[0]:
            aktiv = True if ia is None else r[ia].upper() == "TRUE"
            plan.append((r[0], r[1], r[2], aktiv))
    pause = 0
    if ip is not None and len(rows) > 1:
        try:
            pause = int(float(([c.strip() for c in rows[1]] + [""] * len(head))[ip]))
        except ValueError:
            pause = 0
    return plan, max(pause, 0)


def get_plan(log):
    try:
        fresh = time.time() - os.path.getmtime(CACHE) < MAX_AGE
    except OSError:
        fresh = False
    if not fresh:
        try:
            with urllib.request.urlopen(URL, timeout=15) as f:
                text = f.read().decode("utf-8")
            if parse_plan(text) is None:
                raise ValueError("Blatt fehlt oder hat nicht die Kopfzeile Tag/an/aus")
            os.makedirs(os.path.dirname(CACHE), exist_ok=True)
            with open(CACHE, "w", encoding="utf-8") as f:
                f.write(text)
            log("Zeitplan neu geladen")
        except Exception as e:
            log(f"Zeitplan laden fehlgeschlagen ({e}), nehme gespeicherten Plan")
            if os.path.exists(CACHE):
                os.utime(CACHE)  # nicht jede Minute erneut versuchen
    if os.path.exists(CACHE):
        with open(CACHE, encoding="utf-8") as f:
            return parse_plan(f.read())
    return None


def parse_time(s):
    """'HH:MM' -> Minuten seit Mitternacht; '24:00' = Tagesende."""
    h, m = s.strip().split(":")
    h, m = int(h), int(m)
    if not (0 <= m < 60 and (0 <= h < 24 or (h == 24 and m == 0))):
        raise ValueError(s)
    return h * 60 + m


def pause_aktiv(tage, today, state_file=PAUSE_STATE):
    """Pause 'tage' Tage ab dem Tag, an dem die Zahl zuerst gesehen wurde (heute zaehlt mit)."""
    try:
        with open(state_file) as f:
            st = json.load(f)
    except (OSError, ValueError):
        st = {}
    if tage <= 0:
        if st:
            os.remove(state_file)
        return False
    if st.get("tage") != tage:
        st = {"tage": tage, "start": today.isoformat()}
        os.makedirs(os.path.dirname(state_file), exist_ok=True)
        with open(state_file, "w") as f:
            json.dump(st, f)
    return today < dt.date.fromisoformat(st["start"]) + dt.timedelta(days=tage)


def want_on(plan, now, pause_tage=0, state_file=PAUSE_STATE):
    """True/False nach Plan; None, wenn es keinen Plan gibt."""
    if plan is None:
        return None
    if pause_aktiv(pause_tage, now.date(), state_file):
        return False
    row = None
    for tag, an, aus, aktiv in plan:
        if tag[:2].lower() == TAGE[now.weekday()].lower():
            row = (an, aus, aktiv)
    if row is None or not row[2] or not row[0] or not row[1]:
        return False
    try:
        return parse_time(row[0]) <= now.hour * 60 + now.minute < parse_time(row[1])
    except ValueError:
        return False


def outputs():
    """Liste (Name, aktiv) aller HDMI-Ausgaenge aus wlr-randr."""
    out = subprocess.run(["wlr-randr"], capture_output=True, text=True, check=True).stdout
    res, cur = [], None
    for line in out.splitlines():
        if line and not line[0].isspace():
            # keine virtuellen Ausgaben (NOOP-1) anfassen
            cur = [line.split()[0], True] if line.startswith("HDMI") else None
            if cur:
                res.append(cur)
        elif cur and line.strip().startswith("Enabled:"):
            cur[1] = line.split(":")[1].strip() == "yes"
    return res


def main():
    log = lambda m: print(m, flush=True)
    dry = "--dry-run" in sys.argv
    plan, pause = get_plan(log) or (None, 0)
    want = want_on(plan, dt.datetime.now(), pause)
    if want is None:
        want = True  # kein Plan bekannt -> Bildschirm an lassen
        log("Kein Zeitplan vorhanden, Bildschirm bleibt an")
    for name, active in outputs():
        if active != want:
            log(f"{name}: {'an' if want else 'aus'}" + (" (dry-run)" if dry else ""))
            if not dry:
                subprocess.run(["wlr-randr", "--output", name, "--on" if want else "--off"], check=True)


if __name__ == "__main__":
    main()
