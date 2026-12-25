"""How long does a look at agy's chats take on this phone, with 150 of them? In a folder of its own, with the stand-in for agy from the tests."""
import importlib.util, importlib.machinery, json, os, shutil, sqlite3, subprocess, sys, tempfile, time, uuid
W = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../../..'); d = tempfile.mkdtemp(prefix='bench-'); H = d + '/home'; D = H + '/.gemini/antigravity-cli'
os.makedirs(H + '/.gemini/config'); shutil.copy(W + '/andcode/agy-door', d); json.dump({'mcpServers': {'andchat': {'command': d + '/agy-door'}}}, open(H + '/.gemini/config/mcp_config.json', 'w'))
env = {'HOME': H, 'PATH': os.environ['PATH'], 'LANG': 'C.UTF-8', 'ANDCHAT_AGY': d + '/agy'}
p = subprocess.Popen([W + '/tests/fake_agy', 'acp', '--stdio'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, cwd=d, env=env)
say = lambda **q: (p.stdin.write(json.dumps({'jsonrpc': '2.0', **q}).encode() + b'\n'), p.stdin.flush())
say(id=1, method='session/new', params={'cwd': d, 'mcpServers': []}); i = json.loads(p.stdout.readline())['result']['sessionId']; time.sleep(1)
db = sqlite3.connect(D + '/conversation_summaries.db')
for n in range(150):
    j = str(uuid.uuid4()); f = f'{D}/brain/{j}/.system_generated/logs'; os.makedirs(f)
    with open(f + '/transcript_full.jsonl', 'w') as h:
        for k in range(300): h.write(json.dumps({'step_index': k, 'source': 'MODEL', 'type': 'PLANNER_RESPONSE' if k % 2 else 'USER_INPUT', 'status': 'DONE', 'created_at': 'x', 'content': ('answer ' * 200) if k % 2 else '<USER_REQUEST>\nquestion\n</USER_REQUEST>'}) + '\n')
    db.execute("insert into conversation_summaries (conversation_id, last_modified_time, workspace_uris, title, preview) values (?, ?, ?, ?, 'x')", (j, f'2026-12-01 00:{n // 60:02}:{n % 60:02}', '["file:///workspace"]', f'chat {n}'))
db.commit()
say(id=2, method='session/prompt', params={'sessionId': i, 'prompt': [{'type': 'text', 'text': 'hello'}]})
os.environ.update(env); spec = importlib.util.spec_from_loader('andchat', importlib.machinery.SourceFileLoader('andchat', W + '/andcode/andchat')); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
t = time.time()
while not os.path.exists(d + '/agy/door'): time.sleep(.02)
print(f'door open after {time.time() - t:.2f}s')
for n in range(12):
    t = time.time(); r = m.agy(do='look'); print(f'{(time.time() - t) * 1000:.0f} ms, {len(os.listdir(d + "/agy"))} files', r and r['busy']); time.sleep(.3)
kid = subprocess.run(['pgrep', '-f', d + '/agy-door'], capture_output=True, text=True).stdout.split()[0]
cpu = lambda: sum(map(int, open(f'/proc/{kid}/stat').read().rsplit(')', 1)[1].split()[11:13]))
a = cpu(); time.sleep(20); print('CPU ticks in 20 s while nothing happens:', cpu() - a, 'memory', [l.strip() for l in open(f'/proc/{kid}/status') if 'VmRSS' in l])
t = time.time(); n = len(list(m.files())); print(f'files(): {n} in {(time.time() - t) * 1000:.0f} ms')
p.kill(); p.wait(); shutil.rmtree(d)
