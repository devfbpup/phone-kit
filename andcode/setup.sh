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
for f in andchat andchat-room andchat-hook andchat-server; do put "$H/$f" "/usr/local/bin/$f" 755; done
put "$H/terminal-button.sh" /etc/profile.d/zz-andchat.sh 644
mkdir -p /workspace/.andchat; put "$H/agy-door" /workspace/.andchat/agy-door 755  # agy has a Linux of its own, but the same /workspace
put "$H/../termux/andchat" "$SHARE/termux-andchat" 644  # Termux gets its newest version from here
rm -f /usr/local/bin/andchat-list /usr/local/bin/andchat-live  # parts of the first version
[ -e /usr/local/bin/mychat ] && ! grep -Eq 'andchat newest|Open the newest Claude' /usr/local/bin/mychat || put "$H/mychat" /usr/local/bin/mychat 755  # not over one of yours
[ -e "$HOME/.tmux.conf" ] || put "$H/tmux.conf" "$HOME/.tmux.conf" 600
(cd "$H/.." && pwd) >"$C/source"

# This phone's own key and secret browser address. They are never stored in this folder.
[ -s "$KEY" ] || dropbearkey -t ed25519 -f "$KEY" >/dev/null 2>&1 || { echo "Could not make the key $KEY"; exit 1; }
[ -s "$C/web-secret" ] || head -c 18 /dev/urandom | base64 | tr '+/' '-_' >"$C/web-secret"

# add FILE WORD FILTER: change a JSON file, unless it has this word already, and keep everything else that is in it
add() {
  [ -s "$1" ] || echo '{}' >"$1"
  ! grep -q "$2" "$1" || return 0
  jq "$3" "$1" >"$1.new" || { rm -f "$1.new"; echo "$1 is not valid JSON, so I left it alone. Fix it and run this again."; exit 1; }
  [ -e "$1.before-andchat" ] || cp -p "$1" "$1.before-andchat"
  cat "$1.new" >"$1"; rm "$1.new"
}
# Two ways to open the connection by itself: when AndCode starts, and with every Claude chat (see andchat-server).
mkdir -p /workspace/.and-code
add /workspace/.and-code/startup-commands.json andchat-server '.commands = ((.commands // []) + [{"command": "exec /usr/local/bin/andchat-server stay"}])'
add "$S" andchat-server '.hooks.SessionStart += [{"hooks": [{"type": "command", "command": "/usr/local/bin/andchat-server quiet", "timeout": 15, "async": true}]}]'
# The Claude of AndCode's chat screen and the terminal work together through these (see andchat-room).
add "$S" andchat-hook 'def hook($what; $time): [{"hooks": [{"type": "command", "command": "/usr/local/bin/andchat-hook \($what)", "timeout": $time}]}];
  .hooks.SessionStart += hook("start"; 20) | .hooks.UserPromptSubmit += hook("prompt"; 20) | .hooks.PermissionRequest += hook("ask"; 3600)'
/usr/local/bin/andchat-server
[ "${1:-}" != update ] || { echo "andchat is up to date. Chats that are open in it now get this version when you close them (CTRL+X in the list) and open them again."; exit 0; }
exec python3 -I "$H/pair.py"
