# The terminal's own Claude exists already and answers at once, while AndCode's Claude is starting: slow.sh [TENTHS OF A SECOND]
# Both are left at the end, and that is right: AndCode's one does not know that answer, so it passes everything on to the other.
W=56; . "$(dirname "$0")/app.sh" slow 34; app new; write 'say hello'; got '"type": *"result"' 1 20; stop_app; sleep 1; room; see 'CTRL+F' 15; type 'say first, only the terminal' Enter; see '● first, only' 25; sleep 2
type 'say quick one from the terminal'; app resume; sleep .${1:-3}; tx send-keys -t r Enter; see '● quick one' 25; sleep 3
write 'say now from AndCode'; see '● now from AndCode' 30; got '"type": *"result"' 1 10; sleep 1.5; echo "== $(procs | wc -l) process(es) left"
python3 -I - $HOME $SID $P $RIG/api.log <<'P'
import json, sys, glob
from datetime import datetime
f = glob.glob(f'{sys.argv[1]}/.claude/projects/*/{sys.argv[2]}.jsonl')[0]
t = lambda s: datetime.fromisoformat(s.replace('Z', '+00:00')).timestamp()
began = {json.load(open(x))['pid']: json.load(open(x))['startedAt'] / 1000 for x in glob.glob(sys.argv[1] + '/.claude/sessions/*.json')}
print('running:', {('AndCode' if k == int(sys.argv[3]) else 'terminal'): v for k, v in began.items()})
b = began.get(int(sys.argv[3]))
for l in open(f):
    d = json.loads(l); c = (d.get('message') or {}).get('content')
    if d.get('type') in ('user', 'assistant'): print('  ', f'{t(d["timestamp"]) - b:+6.1f} s', d['type'], (c if isinstance(c, str) else c[0].get('text', ''))[:50])
print('the last request knew:', next((json.loads(l)['all'] for l in reversed(open(sys.argv[4]).readlines()) if 'now from AndCode' in l), None))
P
show; clean_up
