#!/bin/bash
# Sarovar startup screen: a lotus opens while the computer starts, and closes when it shuts down.
#   sudo bash startup-screen.sh           turn it on
#   sudo bash startup-screen.sh remove    put the previous startup screen back
# It adds one theme folder, selects it, and rebuilds the startup file of your newest kernel.
# If any step fails, the previous startup screen is put back. Older kernels are not touched.
set -u
HERE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"; SRC="$HERE/startup/sarovar"
THEMES=/usr/share/plymouth/themes; DEST=$THEMES/sarovar; ENTRY=$DEST/sarovar.plymouth
NOTE=/var/lib/sarovar-startup; LINK=$THEMES/default.plymouth
no() { echo "$1 Nothing was changed."; exit 1; }
[ "$(id -u)" = 0 ] || { echo "Please run this with sudo."; exit 1; }
command -v update-initramfs >/dev/null && command -v lsinitramfs >/dev/null && command -v update-alternatives >/dev/null && [ -e /usr/share/initramfs-tools/hooks/plymouth ] || no "This needs Ubuntu, Mint or Debian with plymouth and initramfs-tools, which was not found."
KERNEL="$(ls -v /boot/initrd.img-* 2>/dev/null | grep -v '\.\(bak\|old\|new\|before-sarovar\|dpkg-.*\)$' | while read -r f; do v="${f#/boot/initrd.img-}"; [ -e "/boot/vmlinuz-$v" ] && [ -d "/lib/modules/$v" ] && echo "$v"; done | tail -n 1)"
[ -n "$KERNEL" ] || no "No startup file was found in /boot."
IMG=/boot/initrd.img-$KERNEL; SAFE=$IMG.before-sarovar
room() { [ "$(df -Pk /boot | awk 'END{print $4}')" -gt $(( $(stat -c %s "$IMG") * $1 / 1024 + 20000 )) ]; }
state() { update-alternatives --query default.plymouth 2>/dev/null | sed -n "s/^$1: //p" | head -n 1; }
unselect() {   # back to whatever was selected before
  local mode old; mode="$(sed -n 1p $NOTE/previous 2>/dev/null)"; old="$(sed -n 2p $NOTE/previous 2>/dev/null)"
  update-alternatives --quiet --remove default.plymouth $ENTRY
  if [ "$mode" = manual ] && [ -e "$old" ]; then update-alternatives --quiet --set default.plymouth "$old"; fi
  rm -rf $DEST $NOTE
}
build() { update-initramfs -u -k "$KERNEL"; }

if [ "${1:-}" = remove ]; then
  [ -e $NOTE/previous ] || { echo "The Sarovar startup screen is not installed."; exit 1; }
  room 1 || no "There is not enough free space in /boot."
  unselect; echo "Rebuilding the startup file. This can take a minute..."
  build || { echo "The rebuild failed. Your computer still starts as before, with the lotus. Try:  sudo update-initramfs -u"; exit 1; }
  echo "Your previous startup screen is back."; exit 0
fi

[ -e "$SRC/sarovar.script" ] && [ -e "$SRC/lotus-39.png" ] || no "Theme files not found."
[ -e "$(plymouth --get-splash-plugin-path)/script.so" ] || no "This version of plymouth cannot play the lotus (its script plugin is missing)."
room 2 || no "There is not enough free space in /boot."
FIRST=1; [ -e $NOTE/previous ] && FIRST=0
if [ $FIRST = 1 ]; then mkdir -p $NOTE; { state Status; state Value; } > $NOTE/previous; fi
cp -p "$IMG" "$SAFE" || { rm -f "$SAFE"; [ $FIRST = 1 ] && rm -rf $NOTE; no "The current startup file could not be saved."; }
back() {
  trap - INT TERM; echo; echo "$1 Putting the previous startup screen back..."
  if [ $FIRST = 1 ]; then unselect; fi
  mv -f "$SAFE" "$IMG" && echo "Done. Your computer starts exactly as it did before."; exit 1
}
trap 'back "Stopped."' INT TERM
rm -rf $DEST.new; { mkdir -p $DEST.new && cp "$SRC"/* $DEST.new/ && chown -R root:root $DEST.new && chmod -R u=rwX,go=rX $DEST.new; } || { rm -rf $DEST.new; back "Copying the theme failed."; }
rm -rf $DEST; mv $DEST.new $DEST
{ update-alternatives --quiet --install $LINK default.plymouth $ENTRY 40 && update-alternatives --quiet --set default.plymouth $ENTRY; } || back "Selecting the theme failed."
echo "Rebuilding the startup file. This can take a minute..."
build || back "The rebuild failed."
LIST="$(lsinitramfs "$IMG" 2>/dev/null)" || back "The new startup file could not be read."
for f in themes/sarovar/sarovar.script themes/sarovar/lotus-39.png plymouth/script.so; do case "$LIST" in *"$f"*) ;; *) back "The new startup file is incomplete.";; esac; done
trap - INT TERM; rm -f "$SAFE"
grep -qw splash /proc/cmdline || echo "Note: this computer starts without the 'splash' option, so the lotus may not show."
echo "The lotus is ready. You will see it at your next restart."
echo "Undo:  sudo bash $HERE/startup-screen.sh remove"
