# Sets up andchat in Termux, or in another app on this phone that has a Linux terminal, like Horus. AndCode's setup.sh shows
# the line that fetches and runs this, with AT, SSH_PORT and HOST_KEY filled in above. Safe to run again.
# All of it is functions, so that a download that breaks off does nothing.
get_ssh() {
  if [ -n "$TERMUX" ]; then
    pkg install -y openssh
    ssh -V 2>/dev/null || pkg upgrade -y -o Dpkg::Options::=--force-confold  # a fresh Termux can be too old for it
  else
    root=; [ "$(id -u)" = 0 ] || root=sudo
    if command -v apt-get >/dev/null; then $root apt-get update -qq && $root apt-get install -yqq openssh-client
    elif command -v apk >/dev/null; then $root apk add -q openssh-client-default
    fi || true
  fi
  ssh -V 2>/dev/null || { echo "This needs the program ssh. Install it, then paste the line again."; exit 1; }
}
main() {
  set -e
  case "${PREFIX:-}" in *com.termux*) TERMUX=1 BIN=$PREFIX/bin;; *) TERMUX='' BIN=$HOME/.local/bin;; esac
  [ ! -e ~/.config/andchat/web-secret ] || { echo "This is AndCode itself. Paste the line in Termux or in another app."; exit 1; }
  ssh -V 2>/dev/null || get_ssh
  umask 077; mkdir -p ~/.ssh "$BIN"
  T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
  curl -sf "$AT/files" | tar xz -C "$T"
  [ -f ~/.ssh/andchat_ed25519 ] || ssh-keygen -q -t ed25519 -N '' -C "andchat-$([ -n "$TERMUX" ] && echo termux || id -un)" -f ~/.ssh/andchat_ed25519
  curl -sf --data-binary "@$HOME/.ssh/andchat_ed25519.pub" "$AT/key" >/dev/null || { echo "AndCode did not accept the key. Run setup.sh there again."; exit 1; }
  echo "[127.0.0.1]:$SSH_PORT $HOST_KEY" >~/.ssh/andchat_known_hosts
  { echo "#!$BASH"; tail -n +2 "$T/andchat"; } >"$BIN/andchat"; chmod 755 "$BIN/andchat"
  if [ -z "$TERMUX" ]; then
    case ":$PATH:" in *":$BIN:"*) ;; *)
      RC=~/.bashrc; case "${SHELL:-}" in *zsh) RC=~/.zshrc;; esac
      grep -qs andchat $RC || echo 'export PATH="$HOME/.local/bin:$PATH"  # for andchat' >>$RC
      echo; echo "Ready. Open a new terminal and type: andchat"; return;;
    esac
    echo; echo "Ready. Type: andchat"; return
  fi

  # The font has the signs that Claude Code uses. Your own font is kept next to it.
  mkdir -p ~/.termux; F=~/.termux/font.ttf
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
