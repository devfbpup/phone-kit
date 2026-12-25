"""One "agy acp" process, driven like AndCode does it. For refuse.py."""
import json, subprocess, threading, time, os, sys, queue
class Acp:
    def __init__(s, env, cwd):
        s.p = subprocess.Popen(['/content/a/agy', 'acp', '--stdio'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=open('/content/acp.err', 'a'), env=env, cwd=cwd, text=True); s.n = 0; s.q = {}; s.got = []
        threading.Thread(target=s.read, daemon=True).start()
    def read(s):
        for l in s.p.stdout:
            try: d = json.loads(l)
            except ValueError: print('?', l[:200]); continue
            if 'id' in d and 'method' not in d: s.q[d['id']].put(d)
            elif d.get('method') == 'session/request_permission':
                o = d['params']['options']; s.send({'jsonrpc': '2.0', 'id': d['id'], 'result': {'outcome': {'outcome': 'selected', 'optionId': next((x['optionId'] for x in o if 'allow' in x.get('kind', '')), o[0]['optionId'])}}}); s.got.append(('permission', d['params'].get('toolCall', {}).get('title')))
            elif d.get('method') == 'session/update':
                u = d['params']['update']; s.got.append((u.get('sessionUpdate'), (u.get('content') or {}).get('text') if isinstance(u.get('content'), dict) else u.get('title') or u.get('status')))
            else: s.got.append(('other', l[:160]))
    def send(s, d): s.p.stdin.write(json.dumps(d) + '\n'); s.p.stdin.flush()
    def ask(s, method, wait=30, **params):
        s.n += 1; s.q[s.n] = queue.Queue(); s.send({'jsonrpc': '2.0', 'id': s.n, 'method': method, 'params': params})
        try: d = s.q[s.n].get(timeout=wait)
        except queue.Empty: return {'error': 'no answer to ' + method}
        return d.get('result', d.get('error') and {'error': d['error']})
    def prompt(s, i, text, **k):
        s.got.clear(); r = s.ask('session/prompt', sessionId=i, prompt=[{'type': 'text', 'text': text}], **k); time.sleep(.3)
        return r, [x for x in s.got if x[0] not in ('available_commands_update',)]
