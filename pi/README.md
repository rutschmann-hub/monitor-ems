# Raspberry Pi als Signage-Player

Ein Pi 4 startet in Chromium im Vollbild mit <https://rutschmann-hub.github.io/monitor-ems/>.
Das HDMI-Signal wird nach einem Wochenplan aus der Google-Tabelle ein- und ausgeschaltet.
Jede Nacht um 03:00 startet der Pi neu.

Tabelle: <https://docs.google.com/spreadsheets/d/18vz3J_22zN62QApgEvwpHC7ApmGFECdyMeD27PRRtcc/edit>

## Neuen Pi einrichten
1. **Blatt anlegen:** In der Tabelle ein neues Blatt `Tagesplan <Name>` (z. B. `Tagesplan Blau`). Am einfachsten das
   Blatt `Tagesplan Orange` duplizieren und umbenennen. Das Folienblatt muss das **erste** Blatt bleiben.
2. **SD-Karte beschreiben:** Raspberry Pi OS (64-bit, mit Desktop) von raspberrypi.com laden, SHA256 prüfen und auf die
   Karte schreiben (Raspberry Pi Imager oder `dd`). Schreibschutz-Schalter der Karte entsperren.
3. **Erstkonfiguration** (cloud-init) auf die Boot-Partition `bootfs`:
   ```bash
   openssl passwd -6        # auf dem Mac ist das LibreSSL ohne -6: /opt/homebrew/opt/openssl@3/bin/openssl passwd -6
   ./render-user-data.sh HOSTNAME BENUTZER HASH_DATEI ~/.ssh/id_ed25519.pub /Volumes/bootfs/user-data
   ```
   `HASH_DATEI` enthält nur den `$6$…`-Hash und gehört **nicht** ins Repo. Kein WLAN eintragen, nur LAN
   (nur für Tests zu Hause: WLAN in `network-config` auf `bootfs`).
4. Karte in den Pi, LAN und Bildschirm anschließen, einschalten, einige Minuten warten.
5. **Einrichten:**
   ```bash
   scp -r pi BENUTZER@HOSTNAME.local:~/pi
   ssh -t BENUTZER@HOSTNAME.local 'cd ~/pi && ./setup.sh "Tagesplan Blau" [IServ-Adresse]'
   ssh BENUTZER@HOSTNAME.local 'sudo reboot'
   ```
   `setup.sh` richtet Autologin, kein Screen Blanking, VNC, Chromium-Kiosk, Zeitplan und den Neustart um 03:00 ein.
   Die optionale IServ-Adresse wird als Zeit-Reserve (`FallbackNTP`) eingetragen.

## Zeiten ändern (Blatt `Tagesplan …`)
- Eine Zeile je Wochentag `Mo`…`So` mit `an`, `aus` (Format `07:00`, Tagesende `24:00`) und Haken `aktiv`.
  Kein Haken oder leere Zeiten = Tag aus.
- **Pause:** Zahl in `F2` = so viele Tage ab heute aus (heute zählt mit). Danach läuft der Wochenplan wieder.
  Feld leeren beendet die Pause. Dieselbe Zahl erneut nutzen: erst leeren, dann eintragen.
- Änderungen kommen nach höchstens 5 Minuten am Bildschirm an.
- Ist die Tabelle nicht erreichbar, gilt der zuletzt geladene Plan. Gibt es noch keinen, bleibt der Bildschirm an.

## Zugriff
- **SSH:** `ssh BENUTZER@HOSTNAME.local` (nur mit Schlüssel, kein Passwort).
- **VNC:** Mit RealVNC Viewer oder TigerVNC zu `HOSTNAME.local` (Port 5900), Benutzer und Passwort des Pi.
  Die Mac-Bildschirmfreigabe funktioniert mit `wayvnc` meist nicht.
- **Screenshot:** `XDG_RUNTIME_DIR=/run/user/$(id -u) WAYLAND_DISPLAY=wayland-0 grim /tmp/shot.png`

## Logs und Kontrolle
- Zeitplan: `journalctl --user-unit signage-zeitplan -n 20` (auf dem Pi)
- Timer: `systemctl --user list-timers` und `systemctl list-timers nightly-reboot.timer`
- Bildschirmzustand: `XDG_RUNTIME_DIR=/run/user/$(id -u) WAYLAND_DISPLAY=wayland-0 wlr-randr`
- RAM: `free -h` (die Seite hält alle Folien gleichzeitig geladen)

## Wichtige Hinweise
- `kiosk.sh` stellt HDMI-Ausgänge auf 1920×1080, weil feste Seiten (WebUntis) auf 4K winzig würden.
- Chromium startet bei Absturz nach 5 s neu. Hängt er nur, behebt das der Neustart um 03:00.
- `--password-store=basic` verhindert den Schlüsselbund-Dialog von Chromium.
- WLAN darf in der Schule nicht laufen: Karten für die Schule ohne WLAN-Eintrag schreiben.

## Dateien
`kiosk.sh` · `signage-zeitplan.py` + `.service`/`.timer` · `nightly-reboot.service`/`.timer` ·
`user-data.template` + `render-user-data.sh` · `setup.sh` · `ANLEITUNG-claude-code.md`
