# Taps and swipes in the list of commands of the real Codex, in a tab of andchat on a screen of 56x26.
. "$(dirname "$0")/codex.sh"; T=$RIG/cxt; rm -rf "$T"; mkdir -p "$T/tm" "$T/home"
E="env -i PATH=$PATH HOME=$T/home TERM=xterm-256color LANG=C.UTF-8 TMUX_TMPDIR=$T/tm ANDCHAT_RUN=$T/run SSH_CONNECTION=x $OFF"
cat >"$T/a.py" <<P
import types
A = types.ModuleType('andchat'); A.__file__ = '$KIT/andchat'
exec(compile(open(A.__file__).read(), A.__file__, 'exec'), A.__dict__); A.attach('codex-12345678', 'Codex test')
P
$E tmux -u new-session -d -s codex-12345678 -x 56 -y 25 -c "$CX/work" codex --no-daemon
o() { env -u TMUX -u TMUX_PANE tmux -S "$T/outer" -f /dev/null "$@"; }
o new-session -d -x 56 -y 26 $E python3 -IS "$T/a.py"; for i in $(seq 40); do sleep .4; o capture-pane -p | grep -q '^›' && break; done; sleep 1
scr() { o capture-pane -p | sed 's/ *$//' | cat -n | grep -E "^ *[0-9]+\s[›>] |  /|‹|^ *[0-9]+\s {10,}[a-z]" | head -${1:-24}; }
list() { o send-keys C-u; sleep .4; o send-keys -l /; sleep .9; echo "---- $1"; }
tap() { n=$(($(o capture-pane -p | grep -n "  $1" | cut -d: -f1) + ${2:-0})); o send-keys -l "$(printf '\033[<0;6;%dM\033[<0;6;%dm' $n $n)"; sleep 1.3; scr; }
swipe() { for i in $(seq $2); do o send-keys -l "$(printf '\033[<%d;9;12M' $1)"; done; sleep .8; }
list "the list"; scr; list "a tap on /permissions"; tap /permissions; list "a tap on the second line of /approve"; tap /approve 1
list "nine swipes down, two up"; swipe 65 9; swipe 64 2; scr
o send-keys C-u; sleep .4; o send-keys -l "$(printf 'word%d ' $(seq 200))"; for i in $(seq 40); do sleep .2; o capture-pane -p | grep -q word200 && break; done; sleep 2; o send-keys Enter; sleep 3  # longer than the screen
top() { echo "---- $1"; o capture-pane -p | sed -n '2,5p'; }; top "a long chat"; swipe 64 3; top "three swipes up, without the list"
o kill-server; tmux -S "$T/tm/tmux-$(id -u)/default" kill-server; rm -rf "$T" "$CODEX_HOME"
