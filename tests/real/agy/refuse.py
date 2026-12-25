"""What does agy do with a message that comes while it stops or waits for an answer? And how soon is a message in its files? See run.sh."""
import glob, json, os, shutil, sys, time, subprocess
sys.path.insert(0, '/content'); import acp
env = json.load(open('/content/env.json')); H = env['HOME'] = '/content/h6'; D = H + '/.gemini/antigravity-cli'
shutil.rmtree(H, ignore_errors=True); os.makedirs(D); os.makedirs('/content/ws6', exist_ok=True)
s = json.load(open('/content/h3/.gemini/antigravity-cli/settings.json')); s['trustedWorkspaces'] = ['/content/ws6']; json.dump(s, open(D + '/settings.json', 'w'))
a = acp.Acp(env, '/content/ws6'); print(a.ask('initialize', protocolVersion=1, clientCapabilities={'elicitation': {'form': {}}}, clientInfo={'name': 'x', 'version': '1'}) is not None)
i = a.ask('session/new', cwd='/content/ws6', mcpServers=[])['sessionId']
def log(): return open(sorted(glob.glob(D + '/log/acp-server-*.log'))[-1]).read()
def T(): 
    f = f'{D}/brain/{i}/.system_generated/logs/transcript_full.jsonl'; return [json.loads(l) for l in open(f)] if os.path.exists(f) else []
def send(method, **p): a.n += 1; import queue; a.q[a.n] = queue.Queue(); a.send({'jsonrpc': '2.0', 'id': a.n, 'method': method, 'params': p}); return a.n
def say(t): return send('session/prompt', sessionId=i, prompt=[{'type': 'text', 'text': t}])
def came(t, stop=8):
    t0 = time.time()
    while time.time() - t0 < stop:
        if any(t in (x.get('content') or '') for x in T() if x['type'] == 'USER_INPUT'): return round(time.time() - t0, 2)
        time.sleep(.02)
def step(name, f):
    n = len(log()); r = f(); time.sleep(1); print('=====', name, r); print('\n'.join('   ' + l[:260] for l in log()[n:].split('\n') if 'prompt' in l.lower() or 'error' in l.lower() or 'cancel' in l.lower())[:1800], flush=True)
def answer(n, wait=5):
    try: d = a.q[n].get(timeout=wait); return json.dumps(d.get('error') or d.get('result'))[:200]
    except Exception: return 'no answer yet'
def first(): n = say('hello'); return came('hello'), answer(n)
def slow(): n = say('slow3 one'); return came('slow3 one'), answer(n, 8)
def after_stop():
    say('run sleep 20'); came('run sleep 20'); time.sleep(1.5); a.send({'jsonrpc': '2.0', 'method': 'session/cancel', 'params': {'sessionId': i}}); n = say('right after'); return answer(n), came('right after', 3)
def waiting():
    say('call ask_question {"questions": [{"question": "Which one?", "options": ["red", "blue"], "is_multi_select": false}]}'); came('ask_question'); time.sleep(2); n = say('while waiting'); r = answer(n), came('while waiting', 2)
    a.send({'jsonrpc': '2.0', 'method': 'session/cancel', 'params': {'sessionId': i}}); time.sleep(1.5); return r
def command(): n = say('/plan do it'); return came('do it'), answer(n), [x['content'][:120] for x in T() if x['type'] == 'USER_INPUT'][-1]
for f in (first, slow, after_stop, waiting, command): step(f.__name__, f)
print([(x['type'], (x.get('content') or '')[:70]) for x in T()][-12:]); a.p.kill()
