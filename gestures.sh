#!/bin/bash
# Lets the person at the computer read the touchpad (only the touchpad), for three-finger swipes.  Undo: sudo bash gestures.sh remove
set -e; [ "$(id -u)" = 0 ] || { echo "Run it with sudo:  sudo bash $0 $1"; exit 1; }
R=/etc/udev/rules.d/71-sarovar-touchpad.rules
if [ "$1" = remove ]; then rm -f $R; else
printf '# Sarovar: three-finger swipes. Touchpads only; keyboards stay private.\nSUBSYSTEM=="input", KERNEL=="event*", ENV{ID_INPUT_TOUCHPAD}=="1", ENV{ID_INPUT_KEYBOARD}!="1", TAG+="uaccess"\n' > $R; chmod 644 $R; fi
udevadm control --reload; udevadm trigger --subsystem-match=input --action=change; udevadm settle
if [ "$1" = remove ]; then echo "Done. The touchpad is private again after the next restart."; exit 0; fi
if [ -n "$SUDO_USER" ]; then U=$(id -u "$SUDO_USER"); H=$(getent passwd "$SUDO_USER" | cut -d: -f6); D="$(cd "$(dirname "$0")" && pwd)"
  pkill -u "$U" -f 'sarovar.*/gestures\.py' || true
  sudo -u "$SUDO_USER" env HOME="$H" XDG_RUNTIME_DIR=/run/user/$U DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$U/bus setsid python3 "$D/gestures.py" >/dev/null 2>&1 & sleep 1.5
  pgrep -u "$U" -f 'gestures\.py' >/dev/null && echo "Swipes are on. Try three fingers left, right, up or down." || echo "The setup is in place; swipes start after you log out and in."; fi
