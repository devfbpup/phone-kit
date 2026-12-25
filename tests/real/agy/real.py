"""andchat's side, in Alpine: the helpers of the normal tests, but with the real agy, which host.py starts. See run.sh."""
import importlib.util, json, os, re, socket, subprocess, sys, time, unittest
sys.argv = ['x']
spec = importlib.util.spec_from_file_location('t', '/root/kit/tests/test_andchat.py'); t = importlib.util.module_from_spec(spec); spec.loader.exec_module(t)
def host(do, **q):
    with socket.create_connection(('127.0.0.1', 9920)) as s: s.settimeout(40); s.sendall(json.dumps({'do': do, **q}).encode() + b'\n'); return json.loads(s.makefile().readline())
T0 = time.time()
class Proxy:
    def __init__(p, test): p.t = test; p.n = int(time.time()) % 10000 * 100; host('start'); p.ask('initialize', protocolVersion=1, clientCapabilities={'elicitation': {'form': {}}}, clientInfo={'name': 'x', 'version': '1'})
    def ask(p, method, wait=True, **params):
        p.n += 1; n = p.n; host('put', d={'id': n, 'method': method, 'params': params})
        return wait and p.t.until(lambda: next((d for d in host('said') if d.get('id') == n and 'method' not in d), None), 'the answer to ' + method, 25)
    def write(p, i, text): p.ask('session/prompt', False, sessionId=i, prompt=[{'type': 'text', 'text': text}])
    def new(p, text): i = p.ask('session/new', cwd='/workspace', mcpServers=[])['result']['sessionId']; p.write(i, text); return i
    def shown(p, i): return [d['params']['update']['content']['text'] for d in host('said') if d.get('method') == 'session/update' and d['params']['sessionId'] == i and d['params']['update'].get('sessionUpdate') == 'agent_message_chunk']
class Real(t.Phone):
    def step(self, name, *does):
        t1 = time.time()
        try:
            for f in does: r = f()
            print(f'OK   {name} ({time.time() - t1:.1f}s)', flush=True); return r
        except BaseException as e:
            print(f'FAIL {name} ({time.time() - t1:.1f}s): {str(e)[:1500]}', flush=True)
    def show(self, what=''): print(f'--- {what} {time.time() - T0:.0f}s\n' + '\n'.join('   |' + l for l in self.screen().rstrip().split('\n')), flush=True)
    def test_all(self):
        self.env.update(ANDCHAT_AGY='/workspace/.andchat/agy', ANDCHAT_DIR='/workspace')
        p = Proxy(self); i = p.new('first question'); st = self.step
        st('list', lambda: self.until(lambda: 'first question' in self.cmd('list').stdout or 'Answer to' in self.cmd('list').stdout, 'the list')); print(self.cmd('list').stdout)
        st('open', lambda: self.open(i), lambda: self.see('● Answer to: first question')); self.show('open')
        st('terminal', lambda: self.type('from the terminal\r'), lambda: self.see('● Answer to: from the terminal')); print('andcode shows', p.shown(i))
        st('andcode', lambda: p.write(i, 'slow3 from andcode'), lambda: self.see('● Answer to: slow3 from andcode')); print('andcode shows', p.shown(i)[2:])
        st('step', lambda: p.write(i, 'run sleep 30; echo x'), lambda: self.see('Running…')); self.show('step')
        st('stop', lambda: self.tap('Stop '), lambda: self.tap('Really stop?'), lambda: self.see('Stopped. What should agy')); 
        st('at once', lambda: self.type('run echo hi; ls /nowhere\r'), lambda: self.see('Exit code 2'), lambda: self.see('● Answer to: ')); self.show('after stop')
        m = self.module(); st('while it stops', lambda: p.write(i, 'run sleep 31; echo x'), lambda: self.see('sleep 31'), lambda: m.agy(do='stop', id=i), lambda: m.agy(do='say', id=i, text='typed too soon'), lambda: self.see('● Answer to: typed too soon'))
        st('meanwhile', lambda: p.write(i, 'run sleep 4; echo A'), lambda: self.see('Running…'), lambda: self.type('sent meanwhile\r'), lambda: self.see('● Answer to: sent meanwhile')); self.show('meanwhile'); print('andcode shows', p.shown(i)[-4:])
        q = 'call ask_question {"questions": [{"question": "Which one?", "options": ["red", "blue"], "is_multi_select": false}]}'
        st('question', lambda: p.write(i, q), lambda: self.see('? Which one?')); self.show('question'); print(self.cmd('list').stdout)
        time.sleep(.8); st('answer', lambda: self.tap(' blue'), lambda: self.see('● Answer to: Which one? blue')); self.show('answer')
        st('error', lambda: self.type('fail500 now\r'), lambda: self.see('● agy: Error 400')); 
        st('usage', lambda: self.type('/usage\r'), lambda: self.see('only on')); self.show('error and usage')
        st('compact', lambda: self.type('/compact\r'), lambda: self.see('The chat was summarized')); 
        st('commands', lambda: self.type('/'), lambda: self.see('/goal')); self.show('commands'); self.keys('Escape'); self.gone('/goal'); self.keys('C-u'); self.gone('❯ /\n')
        st('files', lambda: self.type('call write_file {"Path": "/workspace/b.txt", "Content": "x\\ny\\n", "Overwrite": true}\r'), lambda: self.see('Created file'), lambda: self.type('call edit_file {"Path": "/workspace/b.txt", "Target": "y", "Replacement": "z"}\r'), lambda: self.see('Made 1 replacement'),
           lambda: self.type('call update_steps {"steps": [{"title": "one", "status": "done"}, {"title": "two", "status": "in_progress"}]}\r'), lambda: self.see('☐ two')); self.show('files')
        png = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
        st('picture', lambda: p.ask('session/prompt', False, sessionId=i, prompt=[{'type': 'text', 'text': 'what is this'}, {'type': 'image', 'data': png, 'mimeType': 'image/png'}]), lambda: self.see('● Answer to: what is this')); self.show('picture')
        st('only a picture', lambda: p.ask('session/prompt', False, sessionId=i, prompt=[{'type': 'image', 'data': png, 'mimeType': 'image/png'}]), lambda: self.see('(a picture)')); self.show('only a picture')
        print('title:', host('title')); n = self.cmd('list').stdout; print(n); assert n.count('agy') == 1 or print('FAIL title chat is in the list')
        st('agy ends', lambda: host('kill'), lambda: self.gone('⇄ AndCode'), lambda: self.type('hello\r'), lambda: self.see('agy does not run right now')); print('left:', host('ps'))
        p = Proxy(self); j = p.new('another chat'); st('loaded again', lambda: self.see('⇄ AndCode'), lambda: self.keys('Enter'), lambda: self.until(lambda: re.search('❯ hello\n\n● Answer to: ', self.screen()), 'an answer to hello')); self.show('at the end'); print('andcode shows', p.shown(i)); print(self.cmd('list').stdout); print('door:', host('ps'))
        print('log:', open('/workspace/.andchat/agy/door.log').read()[-1500:] if os.path.exists('/workspace/.andchat/agy/door.log') else 'nothing in the log'); host('kill')
unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromName('test_all', Real))
