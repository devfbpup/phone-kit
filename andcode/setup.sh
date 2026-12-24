#!/bin/sh
# Sets up andchat in AndCode (Tools > Terminal). Safe to run again: it updates everything and keeps your settings.
#   sh setup.sh          set up, then connect Termux
#   sh setup.sh update   only put this version in place (andchat update does that)
set -e
H=$(cd "$(dirname "$0")" && pwd); : "${HOME:=/root}"
C=$HOME/.config/andchat; S=$HOME/.claude/settings.json; SHARE=/usr/local/share/andchat; KEY=/etc/dropbear/dropbear_ed25519_host_key
[ -f /etc/alpine-release ] && [ "$(id -u)" = 0 ] || { echo "Run this inside AndCode (Tools > Terminal), not in Termux."; exit 1; }
echo "Installing..."
apk add -q bash dropbear fzf jq python3 tmux ttyd
umask 077; mkdir -p "$C" "$HOME/.ssh" "$HOME/.claude" /etc/dropbear "$SHARE"

# put FILE PLACE MODE: replaces a file in one step, because it may be in use right now
put() { cp "$1" "$2.new"; chmod "$3" "$2.new"; mv "$2.new" "$2"; }
put "$H/andchat" /usr/local/bin/andchat 755
put "$H/andchat-server" /usr/local/bin/andchat-server 755
put "$H/terminal-button.sh" /etc/profile.d/zz-andchat.sh 644
put "$H/../termux/andchat" "$SHARE/termux-andchat" 644  # Termux gets its newest version from here
rm -f /usr/local/bin/andchat-list /usr/local/bin/andchat-live  # parts of the first version
[ -e /usr/local/bin/mychat ] || put "$H/mychat" /usr/local/bin/mychat 755
[ -e "$HOME/.tmux.conf" ] || put "$H/tmux.conf" "$HOME/.tmux.conf" 600
(cd "$H/.." && pwd) >"$C/source"

# This phone's own key and secret browser address. They are never stored in this folder.
[ -s "$KEY" ] || dropbearkey -t ed25519 -f "$KEY" >/dev/null 2>&1 || { echo "Could not make the key $KEY"; exit 1; }
[ -s "$C/web-secret" ] || head -c 18 /dev/urandom | base64 | tr '+/' '-_' >"$C/web-secret"

# add FILE FILTER: change a JSON file once, and keep everything else that is in it
add() {
  [ -s "$1" ] || echo '{}' >"$1"
  ! grep -q andchat-server "$1" || return 0
  jq "$2" "$1" >"$1.new" || { rm -f "$1.new"; echo "$1 is not valid JSON, so I left it alone. Fix it and run this again."; exit 1; }
  cp -p "$1" "$1.before-andchat"; cat "$1.new" >"$1"; rm "$1.new"
}
# Two ways to open the connection by itself: when AndCode starts, and with every Claude chat (see andchat-server).
mkdir -p /workspace/.and-code
add /workspace/.and-code/startup-commands.json '.commands = ((.commands // []) + [{"command": "exec /usr/local/bin/andchat-server stay"}])'
add "$S" '.hooks.SessionStart = ((.hooks.SessionStart // []) + [{"hooks": [{"type": "command", "command": "/usr/local/bin/andchat-server quiet", "timeout": 15, "async": true}]}])'
/usr/local/bin/andchat-server
[ "${1:-}" != update ] || { echo "andchat is up to date."; exit 0; }
exec python3 -I "$H/pair.py"
