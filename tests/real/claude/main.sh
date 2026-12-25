# real Claude Code, stand-in API: AndCode, then the terminal alone, then AndCode again. Who answers, and how many processes are left?
W=56; . "$(dirname "$0")/app.sh" main 34; app new; write 'say hello'; got '"type": *"result"' 1 20; room; see '⇄ AndCode'; type 'say one from the terminal' Enter; see '● one from the terminal' 15; got '"type": *"result"' 2
echo "== 1. both places: $(procs | wc -l) process"
stop_app; sleep 1.5; type 'say three, AndCode is closed' Enter; see '● three, AndCode' 25; echo "== 2. AndCode closed: $(procs | wc -l) process"; sleep 1
app resume; write 'say four from AndCode again'; see '● four from AndCode again' 25; got '"type": *"result"' 1 10; sleep 1.5; echo "== 3. AndCode again: $(procs | wc -l) process"; show; grep 'four from AndCode' $RIG/api.log | tail -1 | python3 -I -c "import json, sys; print('the last request knew:', json.loads(sys.stdin.read())['all'])"
python3 -I - $HOME $SID <<'P'
import json, sys, glob
f = glob.glob(f'{sys.argv[1]}/.claude/projects/*/{sys.argv[2]}.jsonl')[0]
print('entries of a kind that counts, in the file:')
for l in open(f):
    d = json.loads(l)
    if d.get('type') in ('user', 'assistant', 'system') or (d.get('attachment') or {}).get('type') == 'queued_command': print('  ', d.get('timestamp', '')[11:23], d['type'], d.get('subtype') or '', d.get('entrypoint'))
P
clean_up
