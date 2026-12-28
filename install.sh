#!/bin/bash
# Sarovar for Cinnamon. Run as your normal user:  ./install.sh
# Options: --yes (no questions)  --no-prompt (leave the terminal prompt alone)  --force (skip the version check)
set -e
cd "$(dirname "$(readlink -f "$0")")"
YES= PROMPT=ask FORCE=
for a in "$@"; do case $a in --yes) YES=1;; --no-prompt) PROMPT=no;; --force) FORCE=1;; *) sed -n '2,3s/^# //p' "$0"; exit 1;; esac; done
ask() { [ -n "$YES" ] && return 0; read -rp "$1 [y/N] " r; [[ $r == [yY]* ]]; }
[ "$(id -u)" != 0 ] || { echo "Please run this as your normal user, not with sudo."; exit 1; }
V="$(cinnamon --version 2>/dev/null | grep -oE '[0-9]+\.[0-9]+' | head -1)"
[ -n "$V" ] || { echo "This theme is for the Cinnamon desktop, which was not found."; exit 1; }
if [ -z "$FORCE" ] && [ "$(printf '%s\n' 6.6 "$V" | sort -V | head -1)" != 6.6 ]; then echo "Sarovar needs Cinnamon 6.6 or newer; you have $V. Use --force to try anyway."; exit 1; fi

need=()
command -v dconf >/dev/null || need+=(dconf-cli)
python3 -c 'import gi' 2>/dev/null || need+=(python3-gi)
python3 -c 'import cairo' 2>/dev/null || need+=(python3-cairo)
[ -d /usr/share/icons/Papirus-Dark ] || [ -d ~/.local/share/icons/Papirus-Dark ] || [ -d ~/.icons/Papirus-Dark ] || need+=(papirus-icon-theme)
[ -n "$(fc-list 'URW Gothic' file)" ] || need+=(fonts-urw-base35)
[ -n "$(fc-list 'Inter' file)" ] || need+=(fonts-inter)
[ -n "$(fc-list 'JetBrains Mono' file)" ] || need+=(fonts-jetbrains-mono)
python3 -c "import gi; gi.require_version('ECal','2.0')" 2>/dev/null || need+=(gir1.2-ecal-2.0 gir1.2-edataserver-1.2)
if [ ${#need[@]} -gt 0 ]; then
  echo "These packages complete the look: ${need[*]}"
  if command -v apt-get >/dev/null && [ -z "$YES" ] && ask "Install them now with sudo apt?"; then sudo apt-get install -y "${need[@]}"
  else echo "Continuing without them. Install them later and run this again for the full look."; fi
fi
command -v dconf >/dev/null && python3 -c 'import gi, cairo' || { echo "dconf-cli, python3-gi and python3-cairo are required."; exit 1; }

echo
echo "This changes your theme, icons, wallpaper, panel (one bar on the left) and terminal colours."
echo "Your current settings are saved first, and uninstalling puts them back."
ask "Go ahead?" || exit 0
args=()
if [ $PROMPT = ask ] && ask "Also use the Sarovar terminal prompt? (adds one line to ~/.bashrc)"; then args+=(--prompt); fi
exec python3 sarovar.py install "${args[@]}"
