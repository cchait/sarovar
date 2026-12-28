#!/bin/bash
# Sarovar login screen for LightDM + slick-greeter.
#   sudo bash login-screen.sh           turn it on
#   sudo bash login-screen.sh remove    put the previous login screen back
# It changes one settings file (saved first) and adds one theme and one picture.
set -e
R="${DESTDIR:-}"; HERE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
CONF="$R/etc/lightdm/slick-greeter.conf"; OLD="$CONF.before-sarovar"; NONE="$CONF.was-absent"
THEME="$R/usr/share/themes/Sarovar-Login"; PIC="$R/usr/share/backgrounds/sarovar-night.png"
[ -n "$R" ] || [ "$(id -u)" = 0 ] || { echo "Please run this with sudo."; exit 1; }
if [ "${1:-}" = remove ]; then
  if [ -e "$OLD" ]; then mv -f "$OLD" "$CONF"; elif [ -e "$NONE" ]; then rm -f "$CONF" "$NONE"; else echo "The Sarovar login screen is not installed."; exit 1; fi
  rm -rf "$THEME"; rm -f "$PIC"; echo "Your previous login screen is back."; exit 0
fi
[ -n "$R" ] || [ -e /usr/share/xgreeters/slick-greeter.desktop ] || { echo "This needs LightDM with slick-greeter, which was not found. Nothing was changed."; exit 1; }
SRC="$HERE/theme/Sarovar"; [ -d "$SRC" ] || SRC="$(getent passwd "${SUDO_USER:-$(id -un)}" | cut -d: -f6)/.themes/Sarovar"
[ -e "$SRC/gtk-3.0/gtk.css" ] && [ -e "$HERE/greeter/night-2.png" ] || { echo "Theme files not found. Nothing was changed."; exit 1; }
rm -rf "$THEME.new"; mkdir -p "$THEME.new" "$(dirname "$PIC")" "$(dirname "$CONF")"
cp -r "$SRC/assets" "$SRC/gtk-3.0" "$SRC/index.theme" "$THEME.new/"
for f in gtk.css gtk-dark.css; do cat "$HERE/greeter/login.css" >> "$THEME.new/gtk-3.0/$f"; done
[ -n "$R" ] || chown -R root:root "$THEME.new"; chmod -R u=rwX,go=rX "$THEME.new"
rm -rf "$THEME"; mv "$THEME.new" "$THEME"; install -m 644 "$HERE/greeter/night-2.png" "$PIC"
if [ ! -e "$OLD" ] && [ ! -e "$NONE" ]; then if [ -e "$CONF" ]; then cp -p "$CONF" "$OLD"; else touch "$NONE"; fi; fi
install -m 644 "$HERE/greeter/slick-greeter.conf" "$CONF"      # last step: the switch
echo "The Sarovar login screen is on. You will see it at your next log out or restart."
echo "Undo:  sudo bash $HERE/login-screen.sh remove"
