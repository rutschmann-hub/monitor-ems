# Auftrag für Claude Code: Raspberry Pi 4 als Signage-Player einrichten

> **So benutzt du diese Datei:** Im Terminal im Ordner `DigitalSignage` `claude` starten und schreiben:
> „Lies `pi/ANLEITUNG-claude-code.md` und arbeite sie Schritt für Schritt ab.“

---

## Ziel
Ein **Raspberry Pi 4 Model B** startet ohne Zutun in **Chromium im Vollbild** und zeigt
<https://rutschmann-hub.github.io/monitor-ems/>. Der Bildschirm wird **nach einem Zeitplan aus der
Google-Tabelle** an- und ausgeschaltet (nur das HDMI-Signal). Wartung per **SSH und VNC** vom Mac aus.

## Regeln für dich (Claude Code)
- Halte dich an `CLAUDE.md` im Repo (Karpathy-Guidelines: minimal, nichts Ungefragtes, Ergebnis prüfen).
- **Jeder Schritt wird geprüft**, bevor du zum nächsten gehst. Was nicht klappt, meldest du ehrlich.
- **Gib nie ein Passwort ein und frag mich nicht nach meinem Klartext-Passwort.** Wo eins nötig ist, erzeuge
  ich es selbst (siehe Schritt 2).
- Alle Skripte und Konfigurationsdateien, die du schreibst, legst du **im Repo unter `pi/`** ab, damit sie
  für weitere Pis wiederverwendbar sind. **Nicht committen**, ohne mich zu fragen.
- Versionsabhängige Dinge (Name des Chromium-Befehls, Mechanismus für die Erstkonfiguration, Name des
  HDMI-Ausgangs) **prüfst du am echten System**, statt sie anzunehmen.

## Feste Vorgaben
| | |
|---|---|
| Gerät | Raspberry Pi 4 Model B (RAM unbekannt → nach dem ersten Start prüfen) |
| System | Raspberry Pi OS **64-bit mit Desktop**, aktuelle Version |
| Netz | **LAN**, Adresse per DHCP, Internet direkt ohne Proxy |
| Uhrzeit | Standard-Zeitserver; **IServ als Reserve** (`FallbackNTP`) |
| Sprache / Zeit | Deutsch, Tastatur `de`, Zeitzone `Europe/Berlin` |
| Fernzugriff | SSH (mit meinem Schlüssel) + VNC |
| Abschalten | nur HDMI-Signal aus/an (`wlr-randr`), **kein** CEC |
| Neustart | jede Nacht um 03:00 |

**Frag mich zu Beginn nach:** Hostname (Vorschlag `signage-1`), Benutzername, Adresse des IServ-Servers
(für die Zeit-Reserve), welcher SSH-Schlüssel genommen werden soll (z. B. `~/.ssh/id_ed25519.pub`;
falls keiner existiert, einen erzeugen).

---

## Schritt 1 – SD-Karte finden ⚠️
1. `diskutil list` ausführen und mir die Ausgabe zeigen.
2. Die SD-Karte anhand von Größe und „external, physical“ bestimmen.
3. **Mich ausdrücklich bestätigen lassen**, welches `/dev/diskN` die SD-Karte ist. Erst danach weiter.
   Eine falsche Platte zu überschreiben, kann man nicht rückgängig machen.

## Schritt 2 – Passwort-Hash von mir holen
Bitte mich, in einem **eigenen Terminalfenster** auszuführen:
```bash
openssl passwd -6
```
Ich gebe dort mein Passwort ein und schicke dir nur den Hash (`$6$…`). Der wird für den Benutzer
verwendet (lokale Anmeldung, VNC). Den Hash nicht ins Repo schreiben.

## Schritt 3 – Image herunterladen und schreiben
1. Das aktuelle **Raspberry Pi OS (64-bit) mit Desktop** von raspberrypi.com herunterladen
   (in einen eigenen leeren Ordner im Scratchpad), **Prüfsumme (SHA256) kontrollieren**.
2. Vorzugsweise die CLI des Raspberry Pi Imager nehmen, falls installiert. Sonst:
   `diskutil unmountDisk /dev/diskN`, dann entpacken und mit `sudo dd … of=/dev/rdiskN bs=4m` schreiben.
   Den genauen Befehl **vorher zeigen** und auf mein OK warten. Für `sudo` tippe ich mein Mac-Passwort selbst.
3. Danach die Boot-Partition (`bootfs`) wieder einhängen.

## Schritt 4 – Erstkonfiguration auf die Boot-Partition
Am Inhalt der Boot-Partition feststellen, **welcher Mechanismus für diese Version gilt** (neuere Versionen:
cloud-init mit `user-data`/`network-config`; ältere: `firstrun.sh` über `cmdline.txt` bzw. `userconf.txt` + `ssh`).
Damit einrichten:
- Hostname, Benutzer mit dem Hash aus Schritt 2, mein öffentlicher SSH-Schlüssel, SSH an
- Sprache, Tastatur, Zeitzone wie oben
- **kein WLAN** (nur LAN)

Karte auswerfen. **Ich** stecke sie in den Pi, schließe LAN + Bildschirm an und sage Bescheid.

## Schritt 5 – Erster Start prüfen
- Pi im Netz finden (`ping <hostname>.local`, sonst frag ich im IServ nach der IP) und per SSH verbinden.
- `free -h` (RAM), `uname -m` (muss `aarch64` sein), `timedatectl` (Zeit synchron?) ausführen und mir zeigen.
- Prüfen, ob diese Adressen erreichbar sind (z. B. `curl -sI`):
  `rutschmann-hub.github.io`, `docs.google.com`, `www.canva.com`.
  Falls nicht: stoppen und mir sagen – dann muss ich den Pi in IServ freigeben.
- System aktualisieren (`sudo apt update && sudo apt full-upgrade -y`), neu starten.

Alles Folgende per SSH auf dem Pi, die Dateien dafür liegen im Repo unter `pi/`.

## Schritt 6 – Grundeinstellungen
- Desktop-Autologin an, **Bildschirmabschaltung (Screen Blanking) aus** – per `raspi-config nonint`.
- **VNC an** (unter Wayland ist das `wayvnc`). Prüfen, dass ich mich vom Mac aus verbinden kann, und mir
  sagen, welchen VNC-Viewer ich nehmen soll (die Mac-Bildschirmfreigabe funktioniert evtl. nicht).
- Zeit: in `/etc/systemd/timesyncd.conf` `FallbackNTP=<IServ-Adresse>` setzen, Dienst neu starten,
  mit `timedatectl timesync-status` prüfen.

## Schritt 7 – Kiosk: Chromium im Vollbild
- Prüfen, ob der Desktop **labwc** ist und wie der Chromium-Befehl heißt (`chromium` oder `chromium-browser`).
- Ein kleines Skript `pi/kiosk.sh` (auf dem Pi z. B. unter `~/kiosk.sh`), das Chromium in einer
  **Endlosschleife** startet: Wird der Browser beendet oder stürzt er ab, startet er nach 5 Sekunden neu.
  ```bash
  #!/bin/bash
  while true; do
    chromium --kiosk --noerrdialogs --disable-infobars --incognito --password-store=basic --autoplay-policy=no-user-gesture-required https://rutschmann-hub.github.io/monitor-ems/
    sleep 5
  done
  ```
- In `~/.config/labwc/autostart` nur dieses Skript eintragen: `~/kiosk.sh &`
- Mauszeiger ausblenden, falls das unter labwc einfach geht. Sonst mir sagen, was möglich ist.
- Neustart, prüfen (Screenshot per `grim` oder Blick per VNC), dass die Seite im Vollbild läuft.
- **Absturz testen:** `pkill chromium` ausführen und prüfen, dass der Browser nach wenigen Sekunden wieder
  im Vollbild mit der Seite erscheint. Ebenso nach Alt+F4 (falls ich eine Tastatur anschließe).
- Hinweis: Hängt der Browser nur (Prozess läuft, Seite eingefroren), greift die Schleife nicht. Dafür ist der
  nächtliche Neustart da (Schritt 9). Mehr nicht bauen, außer ich frage danach.

## Schritt 8 – Zeitplan aus der Google-Tabelle

### Das Blatt (lege **ich** an, du sagst mir genau, wie)
In der Signage-Tabelle
(<https://docs.google.com/spreadsheets/d/18vz3J_22zN62QApgEvwpHC7ApmGFECdyMeD27PRRtcc/edit>)
ein **eigenes Blatt je Pi**, benannt `Tagesplan <Farbe/Name>` (der erste Pi: `Tagesplan Orange`; weitere Pis bekommen je ein eigenes Blatt, damit jeder Monitor eigene Zeiten hat). Der Blattname wird dem Skript als Argument übergeben (`signage-zeitplan.py "Tagesplan Orange"`, steht in `signage-zeitplan.service`). Wichtig: Das Folienblatt muss das **erste** Blatt bleiben, weil die
Signage-Seite ohne Blattnamen das erste Blatt liest. Alle Spalten als **„Nur Text“** formatieren,
damit Google Zeiten und Daten nicht umwandelt.

| Tag | an | aus | aktiv | | Pause (Tage) |
|---|---|---|---|---|---|
| Mo | 07:00 | 24:00 | ☑ | | *(leer)* |
| Di–Fr | 07:00 | 24:00 | ☑ | | |
| Sa, So | 07:00 | 24:00 | ☐ | | |

Regeln (reiner Wochenplan, keine Kalenderdaten):
- Eine Zeile je Wochentag `Mo`…`So`. Spalte `aktiv` ist ein Haken (Datenüberprüfung „Kontrollkästchen“).
- Kein Haken, `an`/`aus` leer oder Tag fehlt → an diesem Tag **aus**. `24:00` = Tagesende.
- **Pause:** Steht in `F2` (Spalte „Pause (Tage)“) eine Zahl N, ist der Bildschirm ab heute N Tage aus
  (heute zählt mit), danach gilt wieder der Wochenplan. Leer oder `0` = keine Pause. Das Skript merkt sich
  den Starttag lokal (`~/.cache/signage-zeitplan/pause.json`); neu starten: Feld leeren, dann Zahl eintragen.
- Ein Bildschirm ist an, wenn `an ≤ jetzt < aus`.

### Das Skript auf dem Pi
- Ein kleines Skript (`pi/signage-zeitplan.sh` o. ä., Bash oder Python aus der Standardbibliothek, **keine
  zusätzlichen Pakete**) liest den Zeitplan als CSV:
  `https://docs.google.com/spreadsheets/d/18vz3J_22zN62QApgEvwpHC7ApmGFECdyMeD27PRRtcc/gviz/tq?tqx=out:csv&sheet=<Blattname, URL-kodiert>`
- Es entscheidet „an“ oder „aus“ und schaltet nur, **wenn sich der Zustand ändert**:
  `wlr-randr --output <HDMI-Ausgang> --on` bzw. `--off`. Den Ausgangsnamen mit `wlr-randr` ermitteln.
- **Ausfallsicher:** Letzten erfolgreich geladenen Zeitplan lokal speichern. Ist die Tabelle nicht erreichbar,
  diesen verwenden. Gibt es noch gar keinen, Bildschirm **an** lassen.
- Ausführen als **systemd-User-Timer jede Minute** (Linger für den Benutzer aktivieren, damit es ohne
  Login läuft; Wayland-Umgebung `WAYLAND_DISPLAY`/`XDG_RUNTIME_DIR` setzen). Die Tabelle höchstens alle
  5 Minuten neu laden.
- Kurze Log-Ausgabe (journald), damit ich mit `journalctl --user -u …` sehe, was passiert.
- Prüfen, ob Chromium nach `--off`/`--on` die Seite noch richtig im Vollbild zeigt. Falls nicht, mir
  sagen und eine einfache Lösung vorschlagen.

### Testen
- Mit einem Testeintrag für den heutigen Wochentag („an“ = jetzt + 2 Min., „aus“ = jetzt + 4 Min.) zeigen, dass der
  Bildschirm an- und ausgeht. Danach mich bitten, die Zeiten wieder zurückzusetzen. Ebenso `Pause (Tage)` = 1 testen.
- Testen, dass bei nicht erreichbarer Tabelle (z. B. falsche URL) der gespeicherte Plan greift.

## Schritt 9 – Nächtlicher Neustart
Täglich 03:00 Neustart (Root-Crontab oder systemd-Timer). Nach dem Neustart muss der Zeitplan
sofort wieder den richtigen Zustand herstellen.

## Schritt 10 – Abschluss
- Ein Skript `pi/setup.sh`, das die Schritte 6–9 (inkl. `kiosk.sh`) auf einem **frisch aufgesetzten** Pi wiederholt, damit
  weitere Pis mit einem Befehl eingerichtet werden können.
- Kurze `pi/README.md`: Wie richte ich einen neuen Pi ein, wie ändere ich Zeiten (→ Blatt `Zeitplan`),
  wie verbinde ich mich per SSH/VNC, wo sehe ich Logs.
- Mir zum Schluss melden: was läuft, was geprüft wurde, was **nicht** geprüft wurde, und den RAM-Wert.
  Bei 2 GB nach einigen Stunden Betrieb `free -h` prüfen (die Seite hält alle Folien gleichzeitig geladen).
