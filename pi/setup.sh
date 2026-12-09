#!/bin/bash
# Richtet auf einem frisch aufgesetzten Raspberry Pi (Pi OS 64-bit mit Desktop, labwc) Schritte 6-9 ein:
# Kiosk (Chromium), Bildschirm-Zeitplan aus der Google-Tabelle, naechtlicher Neustart.
#
# Nutzung (auf dem Pi, im Ordner pi/):  ./setup.sh "Tagesplan Blau" [IServ-Adresse fuer FallbackNTP]
# Vom Mac aus:
#   scp -r pi m_orange@HOSTNAME.local:~/pi && ssh -t m_orange@HOSTNAME.local 'cd ~/pi && ./setup.sh "Tagesplan Blau"'
# Das Blatt "Tagesplan Blau" muss vorher in der Signage-Tabelle angelegt sein (siehe README.md).
set -euo pipefail
BLATT="${1:?Blattname fehlt, z. B. ./setup.sh \"Tagesplan Blau\"}"
NTP="${2:-}"
DIR="$(cd "$(dirname "$0")" && pwd)"
export DEBIAN_FRONTEND=noninteractive
export XDG_RUNTIME_DIR="/run/user/$(id -u)"

echo "== Schritt 6: Grundeinstellungen =="
sudo raspi-config nonint do_boot_behaviour B4   # Desktop mit Autologin
sudo raspi-config nonint do_blanking 1          # Bildschirmabschaltung (Screen Blanking) aus
sudo raspi-config nonint do_vnc 0               # VNC (wayvnc) an
if [ -n "$NTP" ]; then
  f=/etc/systemd/timesyncd.conf
  if grep -q '^#\?FallbackNTP=' $f; then sudo sed -i "s|^#\?FallbackNTP=.*|FallbackNTP=$NTP|" $f
  else echo "FallbackNTP=$NTP" | sudo tee -a $f >/dev/null; fi
  sudo systemctl restart systemd-timesyncd
fi

echo "== Schritt 7: Kiosk =="
sudo apt-get install -y chromium
install -m 755 "$DIR/kiosk.sh" ~/kiosk.sh
mkdir -p ~/.config/labwc
echo '~/kiosk.sh &' > ~/.config/labwc/autostart

echo "== Schritt 8: Zeitplan (Blatt: $BLATT) =="
install -m 755 "$DIR/signage-zeitplan.py" ~/signage-zeitplan.py
mkdir -p ~/.config/systemd/user
sed -E "s|^ExecStart=.*|ExecStart=%h/signage-zeitplan.py \"$BLATT\"|" "$DIR/signage-zeitplan.service" > ~/.config/systemd/user/signage-zeitplan.service
install -m 644 "$DIR/signage-zeitplan.timer" ~/.config/systemd/user/signage-zeitplan.timer
sudo loginctl enable-linger "$USER"
systemctl --user daemon-reload
systemctl --user enable --now signage-zeitplan.timer

echo "== Schritt 9: Neustart um 03:00 =="
sudo install -m 644 "$DIR/nightly-reboot.service" "$DIR/nightly-reboot.timer" /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now nightly-reboot.timer

echo "Fertig. Jetzt neu starten: sudo reboot"
