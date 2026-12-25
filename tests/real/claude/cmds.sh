# What commands do in a process like AndCode's: cmds.sh "/model" "/clear" ...
. "$(dirname "$0")/app.sh" cmds 34; app new; write 'say hello'; got '"type": *"result"' 1 20; n=1
for c in "$@"; do n=$((n+1)); a=$(wc -l <"$O"); write "$c"; got '"type": *"result"' $n 12 >/dev/null; sleep .3; echo "#### $c"; tail -n +$((a+1)) "$O" | python3 -I -c "
import json, sys
for l in sys.stdin:
    d = json.loads(l); t = d['type']
    if t in ('stream_event', 'rate_limit_event') or d.get('subtype') in ('hook_started', 'hook_response'): continue
    m = d.get('message'); c = m.get('content') if isinstance(m, dict) else None
    s = c if isinstance(c, str) else ' '.join(str(b.get('text') or b.get('type')) for b in c or []) or str(d.get('result') or d.get('session_id'))
    print('  ', t, d.get('subtype') or '', '|', s[:230].replace('\n', ' / '))
"; done; ls $HOME/.claude/projects/*/ | head; echo "session was $SID"; clean_up
