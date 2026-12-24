# Sets up andchat in Termux. AndCode's setup.sh shows the line that fetches and runs this, with AT, SSH_PORT and HOST_KEY
# filled in above. Safe to run again. All of it is one function, so that a download that breaks off does nothing.
main() {
  set -e
  case "${PREFIX:-}" in *com.termux*) ;; *) echo "Paste this line in Termux."; exit 1;; esac
  if ! ssh -V 2>/dev/null; then
    pkg install -y openssh
    ssh -V 2>/dev/null || pkg upgrade -y -o Dpkg::Options::=--force-confold  # a fresh Termux can be too old for it
  fi
  umask 077; mkdir -p ~/.ssh ~/.termux
  T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
  curl -sf "$AT/files" | tar xz -C "$T"
  [ -f ~/.ssh/andchat_ed25519 ] || ssh-keygen -q -t ed25519 -N '' -C andchat-termux -f ~/.ssh/andchat_ed25519
  curl -sf --data-binary "@$HOME/.ssh/andchat_ed25519.pub" "$AT/key" >/dev/null || { echo "AndCode did not accept the key. Run setup.sh there again."; exit 1; }
  echo "[127.0.0.1]:$SSH_PORT $HOST_KEY" >~/.ssh/andchat_known_hosts
  install -m 755 "$T/andchat" "$PREFIX/bin/andchat"

  # The font has the signs that Claude Code uses. Your own font is kept next to it.
  F=~/.termux/font.ttf
  [ ! -e $F ] || cmp -s $F "$T/JuliaMono-Regular.ttf" || cp $F $F.before-andchat
  cp "$T/JuliaMono-Regular.ttf" $F
  # Your own keys stay. Without any, add the usual ones and a button that opens the keyboard (swipe up on / for -).
  P=~/.termux/termux.properties
  touch $P; [ -e $P.before-andchat ] || cp -p $P $P.before-andchat
  grep -q '^ *extra-keys *=' $P || cat >>$P <<'X'

# Added for andchat: the default keys, with a button that opens the keyboard
extra-keys = [['ESC',{key: '/', popup: '-'},'KEYBOARD','HOME','UP','END','PGUP'], ['TAB','CTRL','ALT','LEFT','DOWN','RIGHT','PGDN']]
X
  timeout 15 termux-reload-settings || echo "Close Termux fully and open it again to see the new font and keyboard button."
  echo; echo "Ready. Type: andchat"
}
main </dev/null
