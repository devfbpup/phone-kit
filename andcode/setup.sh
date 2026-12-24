#!/bin/sh
# Run this in AndCode (Tools > Terminal). Safe to run again.
set -e
H=$(cd "$(dirname "$0")" && pwd); C=/root/.config/andchat; S=/root/.claude/settings.json
[ -f /etc/alpine-release ] && [ "$(id -u)" = 0 ] || { echo "Run this inside AndCode, not Termux."; exit 1; }
apk add dropbear tmux ttyd jq python3 bash
command -v ssh-keygen >/dev/null || apk add openssh-keygen
umask 077; mkdir -p "$C" /etc/dropbear /root/.ssh /root/.claude
[ -f /etc/dropbear/dropbear_ed25519_host_key ] || dropbearkey -t ed25519 -f /etc/dropbear/dropbear_ed25519_host_key >/dev/null
# A new secret browser address for this phone. It is never stored in this folder.
[ -s "$C/web-secret" ] || head -c 18 /dev/urandom | base64 | tr '+/' '-_' > "$C/web-secret"
install -m 755 "$H/andchat" "$H/andchat-list" "$H/andchat-server" /usr/local/bin/
[ -e /usr/local/bin/mychat ] || install -m 755 "$H/mychat" /usr/local/bin/mychat
[ -e /root/.tmux.conf ] || cp "$H/tmux.conf" /root/.tmux.conf
# Start automatically with every Claude chat. Other settings are kept.
[ -s "$S" ] || echo '{}' > "$S"
if ! grep -q andchat-server "$S"; then
  cp -p "$S" "$S.before-andchat"; T=$(mktemp)
  jq '.hooks.SessionStart = ((.hooks.SessionStart // []) + [{"hooks":[{"type":"command","command":"/usr/local/bin/andchat-server quiet","timeout":15,"async":true}]}])' "$S" > "$T"
  cat "$T" > "$S"; rm "$T"
fi
/usr/local/bin/andchat-server
# Hand the Termux part to Termux over this phone's own network, for 15 minutes.
W=$(mktemp -d); tar -C "$H/.." -czf "$W/termux.tgz" termux
(cd "$W" && timeout 900 python3 -m http.server 8099 --bind 127.0.0.1 >/dev/null 2>&1; rm -rf "$W") &
for i in 1 2 3 4 5 6 7 8 9 10; do nc -z -w 1 127.0.0.1 8099 && break; sleep 1; done
echo
echo "AndCode is ready. Within 15 minutes, paste this in Termux:"
echo
echo "  curl -s http://127.0.0.1:8099/termux.tgz | tar xz && bash termux/setup.sh"
echo
echo "Leave this terminal open."
