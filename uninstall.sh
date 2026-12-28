#!/bin/bash
# Puts your previous desktop back.
S="$HOME/.local/share/sarovar-theme/sarovar.py"
[ -e "$S" ] || { echo "Sarovar is not installed for this user."; exit 1; }
exec python3 "$S" uninstall
