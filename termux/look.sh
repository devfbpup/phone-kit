# Runs in Termux: adds the keyboard button (swipe up on / for -) and reloads Termux's settings.
P=~/.termux/termux.properties
mkdir -p ~/.termux; touch $P
[ -e $P.before-andchat ] || cp -p $P $P.before-andchat
if ! grep -q '^extra-keys *=' $P; then cat >> $P <<'X'

# Added for andchat: the default keys, with a button that opens the keyboard
extra-keys = [['ESC',{key: '/', popup: '-'},'KEYBOARD','HOME','UP','END','PGUP'], ['TAB','CTRL','ALT','LEFT','DOWN','RIGHT','PGDN']]
X
fi
timeout 15 termux-reload-settings || echo "Close Termux fully and open it again to see the new font and keyboard button."
