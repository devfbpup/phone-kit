# All buttons by tapping, the way you do it: andchat in a terminal app of 56 columns, with Claude Code's question of the first time.
# CHAT=ID does it in a copy of that chat (it is only read). It has to be one from /workspace. A big one shows how fast everything is.
ACCEPTED=; . "$(dirname "$0")/app.sh" taps 26; mkdir -p "$T/tmux"
if [ -n "$CHAT" ]; then
  mkdir -p "$HOME/.claude/projects/-workspace"; cd /workspace; f=$(ls "$OWN"/.claude/projects/-workspace/"$CHAT"*.jsonl | head -1); id=$(basename "$f" .jsonl)
  [ ${#id} = 36 ] || exit 9; sed "s/$id/$SID/g" "$f" >"$HOME/.claude/projects/-workspace/$SID.jsonl"; SDK="$SDK --model default --effort max"; app resume
else app new; write 'say hello'; got '"type": *"result"' 1 20; fi
OUT() { env -u TMUX -u TMUX_PANE HOME=/tmp TERM=xterm-256color LANG=C.UTF-8 tmux -S "$T/out" -f /dev/null "$@"; }
OUT new-session -d -s o -x 56 -y 27 $CLEAN ANDCHAT_RUN=$RUN TMUX_TMPDIR=$T/tmux SSH_CONNECTION=test COLORTERM=truecolor sh -c "python3 -IS $KIT/andchat ${SID%%-*} 2>$T/room.err; echo LEFT \$?; sleep 60"
scr() { OUT capture-pane -p -t o; }
shot() { echo "---- $1 ($(($(date +%s)-t0)) s)"; scr | sed 's/[[:space:]]*$//' | awk 'NF{b=0} !NF{b++} b<2'; }
see() { e=$(($(date +%s)+${2:-15})); while [ $(date +%s) -le $e ]; do scr | grep -qF -- "$1" && return 0; sleep .1; done; echo "NOT SEEN: $1"; shot failed; stop_all; exit 1; }
tap() { scr >$T/scr; python3 -I - "$T/scr" "$1" <<'P' >$T/at
import sys
found = [(l.rindex(sys.argv[2]) + 2, n) for n, l in enumerate(open(sys.argv[1]).read().split('\n'), 1) if sys.argv[2] in l]
print(*found[0 if '✕' in sys.argv[2] else -1])
P
read x y <$T/at; OUT send-keys -t o -l "$(printf '\033[<0;%d;%dM\033[<0;%d;%dm' $x $y $x $y)"; }
stop_all() { OUT kill-server; end_tabs $T/tmux; exec 9>&-; sleep .5; kill $P 2>/dev/null; pkill -f -- "$SID" 2>/dev/null; cat $T/room.err; tail -5 $HOME/.config/andchat/room.log 2>/dev/null; }
t0=$(date +%s); see 'Claude Code  CTRL+F' 30; shot "idle" | tail -6
write 'slow 6'; see 'Stop  ESC ESC' 20; sleep 1; tap 'Claude Code  CTRL'; see 'opens when Claude is done.'; shot "tapped while it works" | tail -8
see 'WARNING' 30; shot "first time"; OUT send-keys -t o Enter; see 'Not opened'; shot 'after "No, exit"' | tail -9
tap 'Claude Code  CTRL'; see 'WARNING'; OUT send-keys -t o Down; sleep .4; OUT send-keys -t o Enter; see 'bypass permissions on' 25; sleep 1; shot 'after "Yes, I accept"' | sed -n '1,4p;$p'
tap '✕ Claude Code'; see 'Claude Code  CTRL+F' 12; shot "closed with ✕" | sed -n '1,3p'; shot x | tail -4
tap 'Claude Code  CTRL'; see 'bypass permissions on' 25; sleep 1; OUT send-keys -t o C-c; sleep .4; OUT send-keys -t o C-c; see 'Claude Code  CTRL+F' 12; shot "closed with Ctrl+C twice" | tail -5
tap 'Chats  CTRL'; see 'LEFT'; shot "chats" | head -4; stop_all; true
