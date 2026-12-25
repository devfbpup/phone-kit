# How long the first list takes, a command that opens Claude Code's own screen, and one that is not in the list.
. "$(dirname "$0")/env.sh" slash3; mkdir -p $T/tm $T/run $HOME/.config/andchat; I=22222222-2222-4222-8222-222222222222; cd $T/work
( line 'say hello'; sleep 4 ) | timeout 20 $CLEAN ANDCODE_ANDROID_SESSION_ID=$I $SDK --session-id $I >/dev/null 2>&1
E="$CLEAN TMUX_TMPDIR=$T/tm ANDCHAT_RUN=$T/run ANDCHAT_DIR=$T/work SSH_CONNECTION=x"
o() { env -u TMUX -u TMUX_PANE tmux -S $T/outer -f /dev/null "$@"; }
scr() { o capture-pane -p | sed 's/ *$//' | grep -v '^$' | tail -${1:-16} | cut -c1-56; }
o new-session -d -x 56 -y 26 $E python3 -IS $KIT/andchat 22222222; sleep 4; o send-keys -l /; t0=$(ms)
for i in $(seq 60); do s=$(o capture-pane -p); echo "$s" | grep -q "/add-dir" && break; sleep .3; done; echo "whole list after $(($(ms) - t0)) ms"; scr 20
o send-keys C-u; sleep .3; o send-keys -l /status; sleep .5; o send-keys Enter; sleep 6; echo "--- /status"; scr 14; o send-keys Escape; sleep .6; o send-keys Escape; sleep .6; o send-keys -l /exit; sleep .4; o send-keys Enter; for i in 1 2 3 4 5 6 7 8 9; do sleep .5; o capture-pane -p | grep -q 'CTRL+F' && break; done
o send-keys -l '/scroll-speed'; sleep .4; echo '--- typed, not in the list'; o send-keys Enter; python3 -I - <<P
import subprocess, time
t = time.time()
while time.time() - t < 25:
    x = subprocess.run(['tmux', '-S', '$T/outer', 'capture-pane', '-p'], capture_output=True, text=True).stdout
    if '✕ Claude Code' in x and 'croll' in x.split('✕ Claude Code')[1] and 'Opening' not in x: break
    time.sleep(.2)
print(round(time.time() - t, 1), 's')
P
sleep .5; scr 12
o kill-server; end_tabs $T/tm; sleep .5; ps -o pid,args | grep "$T\|0000-4000-8000-000000000000" | grep -v grep | cut -c1-90
