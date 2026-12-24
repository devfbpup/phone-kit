#!/data/data/com.termux/files/usr/bin/bash
# Run this in Termux, after andcode/setup.sh. Safe to run again.
set -e
H=$(cd "$(dirname "$0")" && pwd)
case "$PREFIX" in *com.termux*) ;; *) echo "Run this inside Termux."; exit 1;; esac
command -v ssh >/dev/null && command -v ssh-keygen >/dev/null || pkg install -y openssh
umask 077; mkdir -p ~/.ssh ~/.termux
[ -f ~/.ssh/andchat_ed25519 ] || ssh-keygen -q -t ed25519 -N '' -C andchat-termux -f ~/.ssh/andchat_ed25519
# First contact with AndCode: remember its key, so later connections are checked against it.
[ -s ~/.ssh/andchat_known_hosts ] || ssh-keyscan -p 8024 -t ed25519 127.0.0.1 2>/dev/null > ~/.ssh/andchat_known_hosts || true
[ -s ~/.ssh/andchat_known_hosts ] || { echo "AndCode is not answering. Run: andchat-server   in its terminal, then this again."; exit 1; }
install -m 755 "$H/andchat" "$PREFIX/bin/andchat"
if [ -e ~/.termux/font.ttf ] && ! cmp -s ~/.termux/font.ttf "$H/JuliaMono-Regular.ttf"; then cp ~/.termux/font.ttf ~/.termux/font.ttf.before-andchat; fi
cp "$H/JuliaMono-Regular.ttf" ~/.termux/font.ttf
bash "$H/look.sh"
echo
echo "One last step. Paste this line in AndCode's terminal:"
echo
echo "  andchat addkey '$(cat ~/.ssh/andchat_ed25519.pub)'"
echo
echo "Then type here: andchat"
