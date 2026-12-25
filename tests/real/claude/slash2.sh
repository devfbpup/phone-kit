# The list of commands by tapping, in a tab. Then /clear while AndCode has no Claude, and AndCode joins the new chat.
W=56; . "$(dirname "$0")/app.sh" slash2 27; app new; write 'say hello'; got '"type": *"result"' 1 20; stop_app
export TERM=xterm-256color
OUT="$CLEAN ANDCHAT_RUN=$RUN SSH_CONNECTION=x COLORTERM=truecolor TMUX_TMPDIR=$T"
tx new-session -d -s r -x 56 -y 27 -c "$T/work" $OUT sh -c "python3 -IS $KIT/andchat ${SID%%-*}; echo LEFT; sleep 60"
tapon() { p=$(tx capture-pane -p -t r | python3 -I -c "
import sys
for n, l in enumerate(sys.stdin.read().split('\n'), 1):
    if sys.argv[1] in l: print(f'{l.index(sys.argv[1]) + 2};{n}'); break
" "$1"); [ -n "$p" ] || { echo "NOT THERE: $1"; fail; }; tx send-keys -t r -l "$(printf '\033[<0;%sM\033[<0;%sm' "$p" "$p")"; }
see 'CTRL+F' 20; type '/'; see ' /clear' 20; tapon ' /clear'; see 'tap it again' 5; shot "tapped /clear"; sleep .8; tapon ' /clear'; see 'This is a new chat' 15; sleep 1; shot "tapped again"
$OUT tmux ls | cut -c1-40; type 'hello new chat' Enter; see 'echo\|hello' 10; sleep 2
NEW=$($OUT tmux ls -F '#{session_name}' | sed 's/chat-//'); FULL=$(basename $(ls $HOME/.claude/projects/*/$NEW*.jsonl) .jsonl); echo "old ${SID%%-*} new $NEW"; OLD=$SID; SID=$FULL
app resume; sleep 6; write 'from andcode'; see 'from andcode' 40; sleep 2; shot "AndCode joined the new chat"; echo "what AndCode shows:"; show; echo "processes:"; ps -o pid,args | grep -E "claude --(print|resume|session)" | grep "$SID" | grep -v grep | wc -l
type '/perm'; sleep .5; tx send-keys -t r Enter; sleep .4; tx send-keys -t r Enter; see 'Permissions' 15; sleep 1; shot "/permissions"
clean_up; pkill -f -- "$OLD"; true
