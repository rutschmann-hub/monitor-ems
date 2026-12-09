#!/bin/bash
# Startet Chromium im Kiosk-Modus. Wird der Browser beendet oder stuerzt er ab,
# startet er nach 5 Sekunden neu. (Haengt er nur, greift das nicht - dafuer ist der naechtliche Neustart da.)
# Full-HD erzwingen: Auf 4K-Fernsehern bleiben feste Seiten (WebUntis) sonst winzig in einer Ecke.
for o in $(wlr-randr | awk '/^HDMI/{print $1}'); do wlr-randr --output "$o" --mode 1920x1080 || true; done
while true; do
  chromium --kiosk --noerrdialogs --disable-infobars --incognito --password-store=basic --autoplay-policy=no-user-gesture-required https://rutschmann-hub.github.io/monitor-ems/
  sleep 5
done
