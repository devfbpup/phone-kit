# One of your chats on a screen that nobody sees: eye.sh ID. It opens the list of commands and searches in it, but sends nothing.
mkdir -p /tmp/andchat-rig; o() { tmux -S /tmp/andchat-rig/eye.tmux -f /dev/null "$@"; }; [ -n "$1" ] || { echo "Which chat? See: andchat list"; exit 1; }
w() { for i in $(seq 60); do o capture-pane -p -t e | grep -q -- "$1" && return; sleep .2; done; echo "NOT SEEN: $1"; }
o new-session -d -s e -x 56 -y 27 env -u TMUX -u TMUX_PANE SSH_CONNECTION=x TERM=xterm-256color sh -c "andchat $1; echo LEFT; sleep 20"
w 'CTRL+Q'; sleep 1; o send-keys -t e -l /; w '^ */[a-z]'; sleep .3; o capture-pane -p -t e; o send-keys -t e -l mod; sleep .8; echo ------; o capture-pane -p -t e | tail -12
o send-keys -t e C-u; sleep .8; echo ------; o capture-pane -p -t e | tail -6; o send-keys -t e C-q; w LEFT; o kill-server
