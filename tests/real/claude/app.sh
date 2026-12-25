# AndCode, a terminal of 48x32 and what they show: . app.sh NAME [LINES] in a test, after W=COLUMNS
#   app new|resume, stop_app   start Claude like AndCode, and end it like its Stop      write TEXT, got TEXT [TIMES] [SECONDS]   you write there, and it shows up
#   room                       the chat in the terminal                                 type TEXT [KEY], see TEXT [SECONDS], shot   the same for the terminal
. "$(dirname "$0")/env.sh" "$1"; cd "$T/work"; SID=$(cat /proc/sys/kernel/random/uuid); RUN=$T/run; W=${W:-48} Hh=${2:-32}; n=0
printf '{"hooks":{"SessionStart":[{"hooks":[{"type":"command","command":"%s/andchat-hook start","timeout":20}]}],"UserPromptSubmit":[{"hooks":[{"type":"command","command":"%s/andchat-hook prompt","timeout":20}]}]}}' $KIT $KIT >"$HOME/.claude/settings.json"
app() { n=$((n+1)); I=$T/in$n; O=$T/out$n; mkfifo "$I" "$T/po$n"; cat "$T/po$n" >"$O" &
  how="--resume $SID"; [ "$1" != new ] || how="--session-id $SID"
  $CLEAN ANDCODE_ANDROID_SESSION_ID=$SID ANDCHAT_RUN=$RUN CI=1 $SDK $how <"$I" 2>>"$T/err" >"$T/po$n" & P=$!; exec 9>"$I"; }
stop_app() { exec 9>&-; kill $P 2>/dev/null; for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do kill -0 $P 2>/dev/null || break; sleep .1; done; }
write() { line "$1" >&9; }
got() { e=$(($(date +%s)+${3:-12})); while [ $(date +%s) -le $e ]; do [ "$(grep -c -- "$1" "$O")" -ge "${2:-1}" ] && return 0; sleep .1; done; echo "NOT IN ANDCODE: $1"; show; fail; }
tx() { $CLEAN tmux -S "$T/tx" -f /dev/null "$@"; }
room() { tx new-session -d -s r -x $W -y $Hh -c "$T/work" $CLEAN ANDCHAT_RUN=$RUN COLORTERM=truecolor sh -c "python3 -IS $KIT/andchat-room $SID $* 2>$T/room.err; echo ROOM ENDED \$?; sleep 60"; }
shot() { echo "---- $1"; tx capture-pane -p -t r | sed 's/[[:space:]]*$//' | awk 'NF{b=0} !NF{b++} b<2'; }
type() { tx send-keys -t r -l "$1"; [ -z "$2" ] || tx send-keys -t r "$2"; }
see() { e=$(($(date +%s)+${2:-10})); while [ $(date +%s) -le $e ]; do tx capture-pane -p -t r -S -200 | grep -q -- "$1" && return 0; sleep .1; done; echo "NOT SEEN: $1"; fail; }
show() { python3 -I - "$O" <<'P'
import json, sys
for l in open(sys.argv[1]):
    d = json.loads(l); t = d['type']; m = d.get('message'); c = (m or {}).get('content') if isinstance(m, dict) else m
    if t == 'result': print('  FINISHED', d.get('subtype'), '' if 'usage' in d else '(from the terminal side)')
    elif t in ('assistant', 'user'):
        for b in c if isinstance(c, list) else [{'type': 'text', 'text': c}]: print('  ' + ('claude' if t == 'assistant' else 'result') + ':', (b.get('text') or b.get('content') or json.dumps(b.get('input')))[:110].replace('\n', '⏎'))
P
}
fail() { shot "at the failure"; clean_up; exit 1; }
procs() { ps -o pid,args | grep "$SID" | grep -v grep | grep -o 'claude --print.*\|claude --[rs].*' | cut -c1-60; }
clean_up() { exec 9>&-; end_tabs "$T"; tx kill-server 2>/dev/null; sleep .3; kill $P 2>/dev/null; pkill -f -- "$SID" 2>/dev/null; tail -15 "$T/room.err" 2>/dev/null; tail -5 "$HOME/.config/andchat/room.log" 2>/dev/null; true; }
