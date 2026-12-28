#!/bin/bash
# The desktop stops waiting for the network at startup. The network itself still connects as before.  Undo: sudo bash faster-start.sh undo
[ "$(id -u)" = 0 ] || { echo "Run it with sudo:  sudo bash $0 $1"; exit 1; }
S=NetworkManager-wait-online.service
if [ "$1" = undo ]; then systemctl enable $S; echo "Startup waits for the network again."; exit; fi
if grep -Eqs '^[^#].*(\snfs4?\s|\scifs\s|_netdev)' /etc/fstab; then echo "This computer opens network drives at startup, which need that wait. Nothing changed."; exit 1; fi
systemctl disable $S && echo "Done. You will notice it at the next restart."
