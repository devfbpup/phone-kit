#!/usr/bin/python3 -I
"""Tests for andchat. They use their own home folder, tmux server and stand-in agents, so they never touch real chats.
All:  python3 tests/test_andchat.py      One group:  python3 tests/test_andchat.py Reading"""
import glob, importlib.machinery, importlib.util, json, os, random, re, select, shutil, socket, sqlite3, subprocess, sys, tempfile, time, unittest, unittest.mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANDCHAT = ROOT + '/andcode/andchat'
A, B, C = (f'{x * 8}-0000-4000-8000-00000000000{n}' for n, x in enumerate('abc', 1))
X = '01a2a686-3cd9-7c40-a4b5-f31f9d718957'
KEY = 'ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIB7tI0EmZ8K1o9bKq6xkqWvVnq9m0n0m3J3m3J3m3J3m test'

class Phone(unittest.TestCase):
    """A pretend phone with an empty home. An outer tmux plays the terminal app: 48 columns, 36 lines."""
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix='andchat-test-')
        self.home, self.work = self.dir + '/home', self.dir + '/work'
        for d in ('home', 'work', 'bin', 'tmux', 'home/.claude/projects/fake'): os.makedirs(f'{self.dir}/{d}')
        for n in ('claude', 'codex', 'opencode'): os.symlink(ROOT + '/tests/fake_agent', f'{self.dir}/bin/{n}')
        os.symlink(ROOT + '/tests/fake_agy', self.dir + '/bin/agy')
        self.env = {'HOME': self.home, 'ANDCHAT_DIR': self.work, 'PATH': f'{self.dir}/bin:/usr/local/bin:/usr/bin:/bin', 'TMUX_TMPDIR': self.dir + '/tmux',
                    'TERM': 'xterm-256color', 'LANG': 'C.UTF-8', 'SSH_CONNECTION': 'test', 'ANDCHAT_RUN': self.dir + '/run', 'ANDCHAT_AGY': self.dir + '/agy'}
        self.agents = []

    def tearDown(self):
        self.outer('kill-server')
        while left := self.started():  # look again: one of them can start another one at the last moment
            for p in left:
                try: os.kill(p, 9)
                except OSError: pass
            time.sleep(0.1)
        for p in self.agents: p.wait(); p.stdin.close()
        shutil.rmtree(self.dir, ignore_errors=True)

    def started(self):
        """Every process that has the home folder of this test, so also what went to the background."""
        found = []
        for f in glob.glob('/proc/[0-9]*/environ'):
            try:
                with open(f, 'rb') as h:
                    if f'HOME={self.home}'.encode() in h.read().split(b'\0'): found.append(int(f.split('/')[2]))
            except OSError: pass
        return found

    # chats on disk
    def chat(self, i, *said, age=60, cwd=None, extra=(), entry='cli'):
        """A Claude chat file. said: 'you: text' or 'claude: text'. entry: 'sdk-cli' for a chat that was started in AndCode."""
        path = f'{self.home}/.claude/projects/fake/{i}.jsonl'
        with open(path, 'w') as h:
            for s in said:
                who, text = ('user', s[5:]) if s.startswith('you: ') else ('assistant', s[8:])
                h.write(json.dumps({'type': who, 'entrypoint': entry, 'timestamp': '2026-01-01T00:00:00.000Z', 'cwd': cwd or self.work,
                                    'message': {'role': who, 'content': [{'type': 'text', 'text': text}]}}, ensure_ascii=False) + '\n')
            for d in extra: h.write(json.dumps(d) + '\n')
        os.utime(path, (time.time() - age,) * 2)
        return path

    def codex(self, i, *said, age=60, name=None):
        d = self.home + '/.codex/sessions/2026/01/01'
        os.makedirs(d, exist_ok=True)
        path = f'{d}/rollout-2026-01-01T00-00-00-{i}.jsonl'
        with open(path, 'w') as h:
            h.write(json.dumps({'type': 'session_meta', 'payload': {'id': i, 'cwd': self.work}}) + '\n')
            for who, t in said: h.write(json.dumps({'type': 'response_item', 'payload': {'type': 'message', 'role': who, 'content': [{'type': 'input_text', 'text': t}]}}) + '\n')
        os.utime(path, (time.time() - age,) * 2)
        if name:
            with open(self.home + '/.codex/session_index.jsonl', 'a') as h: h.write(json.dumps({'id': i, 'thread_name': name}) + '\n')

    def agent(self, i, status='idle'):
        """Claude in a terminal that is not one of andchat."""
        p = subprocess.Popen([self.dir + '/bin/claude', '--resume', i], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, cwd=self.work, env={**self.env, 'FAKE_STATUS': status})
        self.agents.append(p)
        self.until(lambda: os.path.exists(f'{self.home}/.claude/sessions/{p.pid}.json'))
        return p

    def andcode(self, i, status='idle', slow=0):
        """The Claude process that AndCode's chat screen has for a chat. p.write() is you in AndCode, p.shown() is what you see there.
        slow: how long its status file is half-written, as on a phone with too much to do."""
        out = open(f'{self.dir}/andcode-{len(self.agents)}', 'w+')
        self.addCleanup(out.close)
        passes = subprocess.Popen(['cat'], stdin=subprocess.PIPE, stdout=out)  # a pipe, like the real one
        p = subprocess.Popen([self.dir + '/bin/claude', '--print', '--permission-mode', 'acceptEdits', '--resume', i], stdin=subprocess.PIPE, stdout=passes.stdin, cwd=self.work,
                             env={**self.env, 'ANDCODE_ANDROID_SESSION_ID': i, 'FAKE_STATUS': status, 'FAKE_SLOW': str(slow)})
        passes.stdin.close()
        self.agents.append(p)
        self.addCleanup(passes.wait)
        def write(text): p.stdin.write(json.dumps({'type': 'user', 'message': {'role': 'user', 'content': [{'type': 'text', 'text': text}]}}).encode() + b'\n'); p.stdin.flush()
        def shown():
            with open(out.name) as h: found = [json.loads(l) for l in h if l.endswith('\n')]
            return [d.get('subtype') or d['message']['content'][0].get('text') or d['message']['content'][0]['type'] for d in found]
        p.write, p.shown = write, shown
        self.until(lambda: os.path.exists(f'{self.home}/.claude/sessions/{p.pid}.json'))
        return p

    def hooks(self):
        """The hooks that setup.sh adds."""
        with open(self.home + '/.claude/settings.json', 'w') as h:
            json.dump({'hooks': {e: [{'hooks': [{'type': 'command', 'command': f'{ROOT}/andcode/andchat-hook {w}'}]}] for e, w in (('SessionStart', 'start'), ('UserPromptSubmit', 'prompt'))}}, h)

    # using andchat
    def cmd(self, *args, **env):
        return subprocess.run([sys.executable, '-IS', ANDCHAT, *args], env={**self.env, **env}, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=30)

    def outer(self, *args): return subprocess.run(['tmux', '-S', self.dir + '/outer', '-f', '/dev/null', *args], capture_output=True, text=True)

    def open(self, *args, size=(48, 36), **env):
        """Start andchat on the pretend screen."""
        self.run_on_screen(sys.executable, '-IS', ANDCHAT, *args, size=size, **env)

    at = 'o'  # the pretend screen that the test looks at and types on; a test can have more of them
    def run_on_screen(self, *cmd, size=(48, 36), **env):
        vars_ = [f'{k}={v}' for k, v in {**self.env, **env}.items()]
        self.outer('new-session', '-d', '-s', self.at, '-x', str(size[0]), '-y', str(size[1]), 'sh', '-c', 'trap : INT; "$@"; echo "LEFT $?"; sleep 99', 'sh', 'env', '-i', *vars_, *cmd)

    def screen(self): return self.outer('capture-pane', '-p', '-t', self.at).stdout

    def until(self, ok, what='that', seconds=12):
        end = time.time() + seconds
        while time.time() < end:
            if r := ok(): return r
            time.sleep(0.25)  # every look at the screen starts a program, which is slow on a phone
        self.fail(f'waited for {what!r}, the screen shows:\n{self.screen()}')

    def see(self, text): return self.until(lambda: text in (s := self.screen()) and s, text)
    def gone(self, text): return self.until(lambda: text not in (s := self.screen()) and s, 'no ' + text)
    def keys(self, *k): self.outer('send-keys', '-t', self.at, *k)
    def type(self, text): self.outer('send-keys', '-t', self.at, '-l', text)

    def tap(self, text, times=1):
        line, col = next((n, l.index(text)) for n, l in enumerate(self.see(text).split('\n'), 1) if text in l)
        time.sleep(0.2)
        self.type(''.join(f'\033[<0;{col + 2};{line}{end}' for end in 'Mm' * times))

    def terminal(self, *args):
        """A screen like AndCode's own Terminal, next to the other one."""
        self.at = 't'
        env, self.env = self.env, {k: v for k, v in self.env.items() if k != 'SSH_CONNECTION'}
        self.open(*args, CLAUDE_CODE_DISABLE_ALTERNATE_SCREEN='1'); self.env = env
        self.see('Type a message')

    def tabs(self): return subprocess.run(['tmux', 'ls', '-F', '#{session_name}'], env=self.env, capture_output=True, text=True).stdout.split()

    def module(self, name='/andcode/andchat'):
        old = {k: os.environ.get(k) for k in self.env}
        os.environ.update(self.env)
        try:
            l = importlib.machinery.SourceFileLoader('andchat', ROOT + name)
            m = importlib.util.module_from_spec(importlib.util.spec_from_loader('andchat', l))
            sys.dont_write_bytecode = True
            l.exec_module(m)
            return m
        finally:
            for k, v in old.items(): os.environ.pop(k) if v is None else os.environ.__setitem__(k, v)


class Reading(Phone):
    def test_titles_and_order(self):
        self.chat(A, 'you: <task-notification>\nnoise</task-notification>', 'you: /model', 'you: First real question', age=300)
        self.chat(B, 'you: Old title', age=60, extra=[{'type': 'ai-title', 'aiTitle': 'Made up name'}, {'type': 'custom-title', 'customTitle': 'My own name'}], cwd=self.work + '/app')
        self.chat(C, 'you: hello', age=100000, extra=[{'type': 'ai-title', 'aiTitle': 'Greeting'}])
        self.codex(X, ('user', '# AGENTS.md instructions'), ('user', '<environment_context>x</environment_context>'), ('user', 'codex question'), age=30)
        out = self.cmd('list').stdout.split('\n')
        self.assertEqual([l.split()[0] for l in out[:4]], ['9d718957', 'b' * 8, 'a' * 8, 'c' * 8])
        for l, t in zip(out, ('codex question', 'My own name  [app]', 'First real question', 'Greeting')): self.assertTrue(l.endswith(t), l)
        self.assertIn('5 min ago', out[2])

    def test_codex_name_wins(self):
        self.codex(X, ('user', 'question'), name='Named chat')
        self.assertIn('Named chat', self.cmd('list').stdout)

    def test_search(self):
        self.chat(A, 'you: Fix the login page', 'claude: The white screen came from a missing key', 'claude: Now it says "ready"', age=50)
        self.chat(B, 'you: other', 'claude: something about login', 'claude: and ÉCLAIR আমার বাংলা', age=10)
        ids = lambda *q: [l[0] for l in self.cmd('list', *q).stdout.split('\n') if l]
        self.assertEqual(ids('LOGIN'), ['a', 'b'], 'a title comes before a newer chat that only mentions the word')
        self.assertEqual(ids('white', 'login'), ['a'], 'one word in the title, the other in the text')
        self.assertEqual(ids('screen', 'ready'), ['a'], 'words in different messages')
        self.assertEqual(ids('"ready"'), ['a'])
        self.assertEqual(ids('éclair'), ['b'])
        self.assertEqual(ids('বাংলা'), ['b'])
        self.assertEqual(ids('login', 'nothere'), [])

    def test_message_sent_while_working(self):
        self.chat(A, 'you: start', extra=[{'type': 'attachment', 'attachment': {'type': 'queued_command', 'commandMode': 'prompt', 'prompt': [{'type': 'text', 'text': 'use the blue one'}]}},
                                          {'type': 'attachment', 'attachment': {'type': 'queued_command', 'commandMode': 'task-notification', 'prompt': 'robot text'}}])
        self.assertIn('aaaaaaaa', self.cmd('list', 'blue').stdout)
        self.assertEqual(self.cmd('list', 'robot').stdout, '')
        self.assertIn('use the blue one', self.cmd('_preview', A, '').stdout)

    def test_only_what_was_said_counts(self):
        self.chat(A, 'you: start', extra=[{'type': 'user', 'message': {'content': [{'type': 'tool_result', 'content': 'secretword'}]}}, {'type': 'user', 'isCompactSummary': True, 'message': {'content': 'summaryword'}},
                                          {'type': 'assistant', 'message': {'content': [{'type': 'tool_use', 'name': 'Bash', 'input': {'command': 'toolword'}}]}}])
        for w in ('secretword', 'summaryword', 'toolword'): self.assertEqual(self.cmd('list', w).stdout, '', w)

    def test_control_codes_are_removed(self):
        self.chat(A, 'you: hi \033]0;pwned\007 \033[2J\u202e there', 'claude: ok \033[31m')
        for out in (self.cmd('list').stdout, self.cmd('_preview', A, '').stdout, self.cmd('_rows', '').stdout):
            self.assertNotIn('\033]', out); self.assertNotIn('\033[2J', out); self.assertNotIn('\u202e', out); self.assertNotIn('\033[31m', out)

    def test_broken_files_do_no_harm(self):
        self.chat(A, 'you: good one')
        with open(f'{self.home}/.claude/projects/fake/{B}.jsonl', 'wb') as h: h.write(b'{"type":"user","cwd":"/x"\n\xff\xfe{}\n[1]\nnull\n{"type":"user","message":null}\n')
        open(f'{self.home}/.claude/projects/fake/{C}.jsonl', 'w').close()
        open(f'{self.home}/.claude/projects/fake/notes.jsonl', 'w').close()
        r = self.cmd('list')
        self.assertEqual((r.stderr, len(r.stdout.split('\n'))), ('', 2))

    def test_preview(self):
        self.chat(A, *(f'{"you" if n % 2 else "claude"}: message {n}' for n in range(1, 40)))
        out = self.cmd('_preview', A, '').stdout
        self.assertIn('message 39', out); self.assertIn('message 34', out); self.assertNotIn('message 33', out)
        out = self.cmd('_preview', A, 'message 7').stdout
        self.assertIn('message', out); self.assertIn('\033[33m7', out); self.assertNotIn('message 9', out)

    def test_long_chat_is_read_from_the_end(self):
        self.chat(A, 'you: start', *('claude: ' + 'x' * 200000 for _ in range(3)), 'you: the last words')
        self.assertIn('the last words', self.cmd('_preview', A, '').stdout)

    def test_opencode_new_and_old(self):
        for new in (True, False):
            os.makedirs(self.home + '/.local/share/opencode', exist_ok=True)
            path = self.home + '/.local/share/opencode/opencode.db'
            if os.path.exists(path): os.unlink(path)
            db, t = sqlite3.connect(path), int(time.time() * 1000)
            table = 'session_v2' if new else 'session'
            db.execute(f'create table {table} (id text, title text, directory text, time_updated integer, parent_id text, time_archived integer)')
            db.executemany(f'insert into {table} values (?,?,?,?,?,?)', [('ses_mainAAAAAAAA', 'Garden plan', self.work, t, None, None), ('ses_childBBBBBBB', 'child', self.work, t, 'ses_x', None), ('ses_goneCCCCCCCC', 'archived', self.work, t, None, 5)])
            if new:
                db.execute('create table session_message (id text, session_id text, type text, seq integer, data text)')
                db.execute('create table session_part (message_id text, session_id text, ordinal integer, type text, data text)')
                db.executemany('insert into session_message values (?,?,?,?,?)', [('m1', 'ses_mainAAAAAAAA', 'user', 1, '{"text":"where do the roses go"}'), ('m2', 'ses_mainAAAAAAAA', 'assistant', 2, '{}')])
                db.execute("""insert into session_part values ('m2', 'ses_mainAAAAAAAA', 0, 'text', '{"type":"text","text":"beside the wall"}')""")
            else:
                db.execute('create table message (id text, session_id text, data text)')
                db.execute('create table part (id text, message_id text, session_id text, time_created integer, data text)')
                db.executemany('insert into message values (?,?,?)', [('m1', 'ses_mainAAAAAAAA', '{"role":"user"}'), ('m2', 'ses_mainAAAAAAAA', '{"role":"assistant"}')])
                db.executemany('insert into part values (?,?,?,?,?)', [('p1', 'm1', 'ses_mainAAAAAAAA', 1, '{"type":"text","text":"where do the roses go"}'), ('p2', 'm2', 'ses_mainAAAAAAAA', 2, '{"type":"text","text":"beside the wall"}')])
            db.commit(); db.close()
            self.assertEqual(self.cmd('list').stdout.split()[0], 'AAAAAAAA')
            self.assertIn('Garden plan', self.cmd('list', 'wall roses').stdout)
            out = self.cmd('_preview', 'ses_mainAAAAAAAA', '').stdout
            self.assertLess(out.index('roses'), out.index('wall'))
            self.assertNotIn('archived', self.cmd('list').stdout); self.assertNotIn('child', self.cmd('list').stdout)


class Commands(Phone):
    def test_addkey(self):
        path = self.home + '/.ssh/authorized_keys'
        os.makedirs(self.home + '/.ssh')
        with open(path, 'w') as h: h.write('ssh-ed25519 OLD other')  # no line end
        r = self.cmd('addkey', KEY)
        self.assertIn('Added. SHA256:', r.stdout)
        self.assertIn('already', self.cmd('addkey', *KEY.split()).stdout)
        with open(path) as h: self.assertEqual(h.read(), 'ssh-ed25519 OLD other\n' + KEY + '\n')
        for bad in ('', 'hello', 'ssh-ed25519 AAAA', 'ssh-rsa ' + KEY.split()[1], KEY + '\n' + KEY, 'command="x" ' + KEY): self.assertEqual(self.cmd('addkey', bad).returncode, 1, bad)

    def test_addkey_makes_private_files(self):
        self.cmd('addkey', KEY)
        self.assertEqual([os.stat(self.home + p).st_mode & 0o777 for p in ('/.ssh', '/.ssh/authorized_keys')], [0o700, 0o600])

    def test_web(self):
        self.assertEqual(self.cmd('web').returncode, 1)
        os.makedirs(self.home + '/.config/andchat')
        with open(self.home + '/.config/andchat/web-secret', 'w') as h: h.write('abc\n')
        self.assertEqual(self.cmd('web').stdout, 'http://127.0.0.1:7681/abc/\n')
        with open(self.home + '/.config/andchat/ports', 'w') as h: h.write('SSH=1 WEB=9681\n')
        self.assertEqual(self.cmd('web').stdout, 'http://127.0.0.1:9681/abc/\n')

    def test_ends_a_dead_connection(self):
        """Without its PRoot nothing can be opened or started. Then the program that carries the connection must end too."""
        dead = f"""import errno, runpy, subprocess, sys
def run(*a, **k): raise OSError(errno.ENOSYS, 'Function not implemented')
subprocess.run, sys.argv = run, ['andchat', 'list']
runpy.run_path({ANDCHAT!r}, run_name='__main__')"""
        self.chat(A, 'you: hello')
        r = subprocess.run(['sh', '-c', '"$@"; echo still here', 'sh', sys.executable, '-IS', '-c', dead], env=self.env, capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout, r.stderr), (-9, '', ''))

    def test_update_can_use_the_sign_in_of_andcode(self):
        """git asks our helper for the saved sign-in, and never writes in that file."""
        saved = self.home + '/.git-credentials'
        with open(saved, 'w') as h: h.write('https://x-access-token:made-up@github.com\n')
        with open(ANDCHAT) as h: helper = re.search(r"saved = '(credential\.helper=.*)'\n", h.read())[1]
        git = lambda what, text: subprocess.run(['git', '-c', helper, 'credential', what], input=text, env={**self.env, 'GIT_TERMINAL_PROMPT': '0'}, capture_output=True, text=True).stdout
        self.assertIn('password=made-up\n', git('fill', 'protocol=https\nhost=github.com\n\n'))
        git('approve', 'protocol=https\nhost=github.com\nusername=other\npassword=other\n\n'); git('reject', 'protocol=https\nhost=github.com\nusername=x-access-token\npassword=made-up\n\n')
        with open(saved) as h: self.assertEqual(h.read(), 'https://x-access-token:made-up@github.com\n')

    def test_ctrl_c_while_starting(self):
        """No Python error on the screen, and no signal: ssh would call that a broken connection, and Termux would start again."""
        for program in ('andchat', 'andchat-room'):
            pressed = f"""import builtins, os, runpy, sys
real, sys.argv = builtins.__import__, ['andchat', {A!r}]
def load(name, *a, **k):
    if name == 'subprocess': os.kill(os.getpid(), 2)  # you press Ctrl+C while Python loads this part
    return real(name, *a, **k)
builtins.__import__ = load
runpy.run_path({ROOT + '/andcode/' + program!r}, run_name='__main__')"""
            r = subprocess.run([sys.executable, '-IS', '-c', pressed], env=self.env, capture_output=True, text=True, timeout=20)
            self.assertEqual((r.returncode, r.stdout, r.stderr), (130, '', ''), program)

    def test_nothing_to_list(self):
        self.assertIn('Start one with: andchat new', self.cmd('list').stderr)
        self.chat(A, 'you: hello'); self.assertEqual(self.cmd('list').stderr, ''); self.assertIn('No chats with these words', self.cmd('list', 'zebra').stderr)

    def test_help_and_mistakes(self):
        self.assertIn('andchat new', self.cmd('help').stdout)
        self.assertIn('No such chat', self.cmd('live', 'deadbeef').stderr)
        self.assertIn('Nothing to watch', self.cmd('live').stdout)
        self.assertEqual(self.cmd('list').stdout, '')


class States(Phone):
    def test_words(self):
        for i in (A, B, C): self.chat(i, 'you: ' + i[0])
        self.andcode(A, 'busy'); self.agent(B, 'waiting')
        out = self.cmd('list').stdout
        self.assertIn('a  [working in AndCode]', out); self.assertIn('b  [needs you in another terminal]', out); self.assertTrue(out.rstrip().endswith('c') or 'c\n' in out)

    def test_dead_process_is_not_open(self):
        self.chat(A, 'you: a')
        p = self.agent(A)
        p.kill(); p.wait()
        self.assertNotIn('[', self.cmd('list').stdout)

    def test_reused_process_number(self):
        self.chat(A, 'you: a')
        os.makedirs(self.home + '/.claude/sessions')
        with open(self.home + '/.claude/sessions/1.json', 'w') as h: json.dump({'pid': os.getpid(), 'procStart': '1', 'sessionId': A, 'status': 'idle', 'entrypoint': 'sdk-cli'}, h)
        self.assertNotIn('[', self.cmd('list').stdout)


class Opening(Phone):
    def test_menu_there_and_back(self):
        self.chat(A, 'you: Fix the login page'); self.chat(B, 'you: Plan a trip', 'claude: Take the toy train', age=500); self.codex(X, ('user', 'codex question'), age=900)
        self.open()
        self.see('You ›')
        self.tap('Plan a trip'); self.see(f'FAKE claude {B}'); self.assertIn('‹ Chats  Plan a trip', self.screen().split('\n')[0])
        self.type('one more thing\n'); self.see('SAID one more thing')
        self.keys('C-q'); self.see('Search:')
        s = self.see('open')
        self.assertLess(s.index('Plan a trip'), s.index('Fix the login'), 'the chat used last is on top')
        self.keys('Enter'); self.see('SAID one more thing'); self.tap('‹ Chats'); self.see('Search:')
        self.type('question'); self.gone('Plan a trip'); self.keys('Enter'); self.see(f'FAKE codex {X}'); self.keys('C-q')
        self.see('Search: question'); self.keys('Escape'); self.see('Plan a trip'); self.keys('Escape')
        s = self.see('LEFT 0')
        self.assertEqual([l for l in s.split('\n') if l.strip()], ['LEFT 0'], 'nothing is left on the normal screen')
        self.assertEqual(sorted(self.tabs()), ['chat-bbbbbbbb', 'codex-9d718957'])

    def test_exit_in_the_chat_comes_back(self):
        self.chat(A, 'you: a question')
        self.open(); self.see('You ›'); self.keys('Enter'); self.see('FAKE claude'); self.type('/exit\n'); self.see('Search:'); self.assertEqual(self.tabs(), [])

    def test_new_chat(self):
        self.open(); self.tap('+ Start a new'); s = self.see('FAKE claude')
        i = s.split('FAKE claude ')[1].split()[0]
        self.keys('C-q'); self.see('New chat, nothing said yet')  # not lost, although there is no chat file yet
        self.keys('Down', 'Enter') if '> + Start' in self.screen() else self.keys('Enter')
        self.see('FAKE claude ' + i); self.assertEqual(self.tabs(), ['chat-' + i[:8]])

    def test_new_in_folder(self):
        os.makedirs(self.work + '/my app')
        self.open('new', 'my app'); self.assertIn('/my app', self.see('FAKE claude').replace('\n', '')); self.keys('C-q'); self.see('LEFT 0')

    def test_error_stays_visible(self):
        i = 'dead' + A[4:]
        self.chat(i, 'you: broken chat')
        self.open(); self.see('You ›'); self.keys('Enter'); s = self.see('Press Enter to go back')
        self.assertIn('No conversation found', s); self.keys('Enter'); self.see('Search:'); self.assertEqual(self.tabs(), [])

    def test_taps_in_a_program_that_wants_them(self):
        """They all get there, also the second one of two quick taps."""
        self.codex(X, ('user', 'a question')); self.chat(A, 'you: from a terminal'); self.chat(B, 'you: a question', entry='sdk-cli')
        def two_taps(): self.type('mouse\r'); self.see('MOUSE'); self.tap('MOUSE', 2); self.until(lambda: len(re.findall(r'<0;\d+;\d+M', self.screen())) == 2, 'two taps')
        self.open('9d718957'); self.see('FAKE codex'); two_taps(); self.outer('kill-server')
        self.open('aaaaaaaa'); self.see('FAKE claude'); two_taps(); self.outer('kill-server')  # Claude Code's own screen
        self.open('bbbbbbbb'); self.tap('Claude Code '); self.see('FAKE claude'); two_taps()

    def test_taps_in_the_list_of_codex(self):
        """Codex itself only knows keys there. A tap fills the command in, a swipe goes through the list."""
        self.codex(X, ('user', 'codex chat')); self.env['FAKE_LIST'] = '1'
        self.open(X[-8:]); self.see('› /model '); self.tap('/permissions'); s = self.see('› /permissions\n'); self.assertNotIn('/vim', s)
        self.keys('C-u'); self.see('› /permissions  '); self.tap('/model '); self.see('› /model\n'); self.keys('C-u'); self.see('› /model  '); self.type('\033[<65;9;9M' * 3); self.see('› /vim'); self.type('\033[<64;9;9M'); self.see('› /permissions  ')
        line = self.screen().split('\n').index('  /vim           what it does') + 2; self.type(f'\033[<0;30;{line}M\033[<0;30;{line}m'); self.see('› /vim\n'); self.tap('› /vim'); time.sleep(0.5); self.assertIn('› /vim\n', self.screen())

    def test_close_key(self):
        self.chat(A, 'you: a question')
        self.open(); self.see('You ›'); self.keys('Enter'); self.see('FAKE claude'); self.keys('C-q'); self.see('open'); time.sleep(0.5)
        self.keys('C-x'); self.until(lambda: not self.tabs(), 'the tab closed'); self.until(lambda: 'open' not in self.screen().replace('Tap: open', ''), 'the mark is gone')

    def test_missing_folder(self):
        self.chat(A, 'you: a question', cwd='/not/there')
        self.open('aaaaaaaa'); self.see('The folder of this chat is gone'); self.keys('Enter'); self.see('LEFT 0'); self.assertEqual(self.tabs(), [])

    def test_words_and_ids(self):
        self.chat(A, 'you: a question'); self.chat(B, 'you: b question')
        self.open('b', 'question'); s = self.see('You ›'); self.assertIn('Search: b question', s); self.assertNotIn('a question\n', s.replace('b question', ''))
        self.outer('kill-server'); self.open('bbbbbbbb'); self.see(f'FAKE claude {B}')

    def test_strange_terminal(self):
        self.chat(A, 'you: a question')
        self.open('aaaaaaaa', TERM='xterm-fancy'); self.see('FAKE claude')

    def test_small_screen(self):
        self.chat(A, 'you: a question'); self.open(size=(40, 12)); s = self.see('a question'); self.assertNotIn('You ›', s); self.tap('a question'); self.see('FAKE claude')

    def test_other_chat_in_the_same_tab(self):
        """/clear or /resume in Claude puts another chat in the tab: the old one must open on its own again."""
        self.chat(A, 'you: first chat'); self.chat(B, 'you: second chat', age=900)
        self.open('aaaaaaaa'); self.see('FAKE claude'); self.type(f'/switch {B}\n'); self.see('NOW'); self.keys('C-q'); self.see('LEFT 0'); self.outer('kill-server')
        self.assertIn('second chat  [open]', self.cmd('list').stdout); self.assertEqual(self.tabs(), ['chat-bbbbbbbb'])
        self.open('aaaaaaaa'); self.see(f'FAKE claude {A}'); self.assertEqual(sorted(self.tabs()), ['chat-aaaaaaaa', 'chat-bbbbbbbb'])


class OtherTerminal(Phone):
    """A Claude that you typed in some other terminal cannot be shared, so andchat asks."""
    def test_continue_here(self):
        self.chat(A, 'you: a question')
        p = self.agent(A)
        self.open('aaaaaaaa'); s = self.see('Only watch it live'); self.assertIn('also open in another terminal', ' '.join(s.split()))
        self.keys('Enter'); self.see('FAKE claude'); self.assertEqual(p.wait(5), 143)

    def test_back_leaves_everything_alone(self):
        self.chat(A, 'you: a question')
        p = self.agent(A)
        self.open(); self.see('You ›'); self.keys('Enter'); self.see('Only watch it live'); self.tap('Back'); self.see('Search:'); self.assertIsNone(p.poll()); self.assertEqual(self.tabs(), [])

    def test_working_chat_is_never_closed(self):
        self.chat(A, 'you: a question', 'claude: an answer')
        p = self.agent(A, 'busy')
        self.open('aaaaaaaa'); s = self.see('Watch it live'); self.assertIn('is working', s); self.assertNotIn('Continue here', s)
        self.tap('Watch it'); self.see('view only'); self.assertIn('an answer', self.screen())
        self.chat(A, 'you: a question', 'claude: an answer', 'you: more'); self.see('more'); self.keys('C-c'); self.see('LEFT 0'); self.assertIsNone(p.poll())


class OneChat(Phone):
    """The same chat in AndCode's chat screen and in the terminal: one Claude answers, and both places show everything."""
    def setUp(self):
        super().setUp()
        self.hooks()
        self.chat(A, 'you: first question', 'claude: first answer', entry='sdk-cli')

    def saved(self):
        with open(f'{self.home}/.claude/projects/fake/{A}.jsonl') as h: return h.read()
    def answers(self, text):
        """How often Claude answered this. Twice would mean that two of them were at work."""
        return self.saved().count(f'"Answer to {text}"')

    def answered_by(self, text):
        """The process number of the Claude that did."""
        return next((json.loads(l)['pid'] for l in self.saved().split('\n') if f'"Answer to {text}"' in l), 0)

    def room(self):
        """The program behind the tab, without a tab."""
        m, env = self.module('/andcode/andchat-room'), unittest.mock.patch.dict(os.environ, self.env, clear=True)
        env.start(); self.addCleanup(env.stop)
        r = m.Room(A)
        self.addCleanup(r.close_door)
        return r

    def enough(self):
        """Ends "work 60". So a test does not depend on how fast the phone is."""
        open(self.home + '/enough', 'w').close()

    def test_write_in_both_places(self):
        p = self.andcode(A, slow=0.3)
        self.open('aaaaaaaa'); s = self.see('⇄ AndCode'); self.assertIn('❯ first question', s); self.assertIn('● first answer', s)
        self.type('from the terminal\r'); self.see('● Answer to from the terminal')
        self.until(lambda: p.shown() == ['> 💬 **You, in the terminal:** from the terminal', 'Answer to from the terminal', 'success'], p.shown())
        p.write('from andcode'); s = self.see('● Answer to from andcode'); self.assertIn('❯ from andcode', s)
        p.write('work 60'); self.see('Running…'); self.type('sent meanwhile\r'); self.type('and another\r'); self.see('❯ and another'); self.enough()
        s = self.see('● Answer to and another'); self.assertIn('❯ sent meanwhile', s)
        self.until(lambda: p.shown()[-1] == 'success' and {'> 💬 **You, in the terminal:** sent meanwhile', '> 💬 **You, in the terminal:** and another', 'Answer to and another'} < set(p.shown()), p.shown())
        self.assertEqual([self.answers(x) for x in ('from the terminal', 'from andcode', 'and another')], [1] * 3)
        self.keys('C-q'); self.see('LEFT 0'); self.assertIsNone(p.poll()); self.assertEqual(self.tabs(), ['chat-aaaaaaaa'])

    def test_terminal_first(self):
        """AndCode has no process for this chat. It gets what it missed as soon as you write there."""
        self.open('aaaaaaaa'); self.see('● first answer'); self.type('hello\r'); self.see('● Answer to hello')
        p = self.andcode(A); p.write('here again'); self.see('● Answer to here again')
        self.until(lambda: p.shown()[-1:] == ['success'], 'the end')
        self.assertEqual(p.shown(), ['💻 *In the terminal, since you last wrote here:*', '> 💬 **You, in the terminal:** hello', 'Answer to hello', 'Answer to here again', 'success'])
        self.assertEqual(len(glob.glob(self.home + '/.claude/sessions/*.json')), 1, 'only one Claude is left')
        with open(self.home + '/.config/andchat/args/' + A) as h: self.assertEqual(json.load(h), ['--permission-mode', 'acceptEdits'], 'the settings of AndCode are used here too')

    def test_andcode_joins_a_working_terminal(self):
        """The new process of AndCode does not know the end of the chat. It must not answer, and must show everything."""
        self.open('aaaaaaaa'); self.see('● first answer'); self.type('work 60\r'); self.see('Running…')
        p = self.andcode(A, slow=0.3); p.write('from andcode'); self.see('❯ from andcode'); self.enough(); s = self.see('● Answer to from andcode'); self.assertNotIn('Stopped', s)
        self.until(lambda: p.shown()[-2:] == ['Answer to from andcode', 'success'], p.shown())
        self.assertIn('> 💬 **You, in the terminal:** work 60', p.shown()); self.assertEqual(self.answers('from andcode'), 1)
        self.type('more\r'); self.see('● Answer to more'); self.until(lambda: p.shown()[-3:] == ['> 💬 **You, in the terminal:** more', 'Answer to more', 'success'], p.shown())

    def test_stop_from_both_places(self):
        p = self.andcode(A)
        self.open('aaaaaaaa'); self.see('⇄ AndCode'); p.write('work 60'); self.see('Running…'); self.keys('Escape'); self.see('Really stop?'); self.keys('Escape'); self.see('Stopped. What should')
        self.until(lambda: '⏹ *You stopped Claude in the terminal.*' in p.shown(), p.shown()); self.assertIsNone(p.poll())
        p.write('work 61'); self.see('sleep 61'); self.type('not read yet\r'); time.sleep(1.2); p.kill(); p.wait()
        self.see('Press Enter to send it again'); self.keys('Enter'); self.see('● Answer to not read yet'); self.assertEqual(self.answers('not read yet'), 1)

    def test_claude_codes_own_screen(self):
        p = self.andcode(A)
        self.open('aaaaaaaa'); self.see('⇄ AndCode'); self.keys('C-f'); self.see('FAKE claude'); self.until(lambda: glob.glob(self.home + '/.claude/sessions/*.away'), 'the file out of the way'); self.type('typed there\r'); self.see('SAID typed there')
        self.until(lambda: p.shown() == ['> 💬 **You, in the terminal:** typed there', 'Answer to typed there', 'success'], p.shown())
        self.until(lambda: not glob.glob(self.home + '/.claude/sessions/*.away'), 'the file is back')
        p.write('from andcode'); self.see('● Answer to from andcode'); self.assertIn('❯ typed there', self.screen()); self.assertEqual([self.answers(x) for x in ('typed there', 'from andcode')], [1, 1])
        self.keys('C-f'); self.see('FAKE claude'); self.type('/exit\r'); self.see('CTRL+F')

    def test_buttons(self):
        """Everything that has a key can be tapped too."""
        p = self.andcode(A)
        self.open('aaaaaaaa'); self.see('⇄ AndCode'); self.assertNotIn('Stop', self.screen()); self.assertNotIn('✕', self.screen())
        self.tap('Claude Code '); self.see('FAKE claude'); self.tap('✕ Claude Code'); self.see('CTRL+F'); self.gone('✕'); self.assertIsNone(p.poll())
        p.write('work 60'); self.see('Running…'); self.tap('Stop '); self.see('Really stop?'); self.assertNotIn('Stopped', self.screen()); self.tap('Really stop?'); self.see('Stopped. What should')
        self.tap('CTRL+Q'); self.see('LEFT 0'); self.assertEqual(self.tabs(), ['chat-aaaaaaaa'])

    def test_quick_taps_and_scrolling(self):
        """tmux reports the second of two quick taps in another way. And a finger that moves still scrolls back."""
        def tmux(what): return subprocess.run(['tmux', 'display-message', '-p', '-t', 'chat-aaaaaaaa', what], env=self.env, capture_output=True, text=True).stdout.strip()
        p = self.andcode(A)
        self.open('aaaaaaaa', size=(48, 18)); self.see('⇄ AndCode'); p.write('work 60'); self.see('Running…'); self.tap('Stop ', 2); self.see('Stopped. What should'); time.sleep(0.6); self.assertEqual(tmux('#{pane_in_mode}'), '0', 'the button is not a word to copy')
        for n in range(6): p.write(f'number {n}')
        self.see('● Answer to number 5'); self.assertNotIn('first question\n', self.screen().split('\n', 1)[1])
        for _ in range(9): self.type('\033[<64;9;9M')
        self.see('❯ first question'); self.assertEqual(tmux('#{pane_in_mode}'), '1'); self.type('q'); self.see('CTRL+F')

    def test_a_finger_is_not_exact(self):
        room = self.room()
        room.key, room.shown, room.above = unittest.mock.Mock(), ([('? Sure?', ()), ('1 Yes', ((0, 9, '1'),)), ('❯ ', ()), ('──', ()), ('Stop', ((2, 9, 'stop'),))], (2, 2)), 2
        for x, y in ((5, 9), (5, 5), (1, 14), (99, 14), (5, 20), (5, 12)): room.tap(x, y, 12)
        room.key.assert_not_called(); self.assertEqual(room.text, '')  # next to an answer is no answer
        room.tap(5, 13, 12); room.tap(5, 14, 12); room.tap(5, 15, 12); self.assertEqual(room.key.call_args_list, [unittest.mock.call('stop')] * 3)
        room.tap(5, 11, 12); self.assertEqual(room.text, '')  # that question was answered in AndCode just now
        options = [{'label': x} for x in ('Red', 'Blue', 'Green')]
        room.asks = [('r1', 'AskUserQuestion', {'questions': [{'question': 'Which?', 'multiSelect': True, 'options': options}]})]
        room.shown = [('', ((0, 9, str(n)),)) for n in (1, 2, 3)], (0, 0); room.above = 0
        for y, text in ((0, '1'), (2, '1, 3'), (0, '3'), (1, '3, 2')): room.tap(5, y, 0); self.assertEqual((room.text, room.cur), (text, len(text)))

    def test_double_tap_on_an_answer(self):
        """It answers one question. The next one comes up in the same place, and you have not read that one yet."""
        room, got = self.room(), []
        room.look, room.door, room.reply = lambda: None, 1, lambda i, r: got.append((i, r['behavior']))
        def tap():
            room.shown = room.asking(48), (0, 0)
            room.tap(3, next(n for n, (l, _) in enumerate(room.shown[0]) if 'Yes' in l), 0)
        room.text = 'half a message'; room.ask('r1', 'Bash', {'command': 'ls'}); room.ask('r2', 'Bash', {'command': 'rm -r x'})
        tap(); self.assertEqual((got, room.text), ([], ''), 'it came up just now')
        room.asked -= 1; tap(); tap(); self.assertEqual(got, [('r1', 'allow')]); room.text = 'no'; room.key('\r'); self.assertEqual((got[1:], room.text), ([], 'no'))
        room.asked -= 1; room.key('\r'); self.assertEqual(got[1:], [('r2', 'deny')]); room.door = None

    def test_typed_name_of_a_key(self):
        self.open('aaaaaaaa'); self.see('● first answer'); self.type('^F\r'); self.see('FAKE claude'); self.type('/exit\r'); self.see('CTRL+F'); self.type('ctrl + q\r'); self.see('LEFT 0'); self.assertNotIn('^F', self.saved())

    def test_own_screen_waits_until_claude_is_done(self):
        p = self.andcode(A)
        self.open('aaaaaaaa'); self.see('⇄ AndCode'); p.write('work 60'); self.see('Running…'); self.keys('C-f'); self.see('opens when Claude is done'); time.sleep(1.1); self.keys('C-f'); self.gone('opens when')
        self.tap('Claude Code ', 2); self.see('opens when'); time.sleep(1.5); self.assertIn('opens when', self.screen(), 'a double tap is one tap'); self.type('x'); self.gone('opens when'); self.keys('BSpace', 'C-f'); self.see('opens when'); self.enough(); self.see('FAKE claude'); self.assertEqual(self.answers('work 60'), 1)
        os.unlink(self.home + '/enough'); self.type('work\r'); self.until(lambda: '"work"' in self.saved(), 'the work to begin'); time.sleep(0.5); self.tap('✕ Claude Code'); self.see('This closes when it is done'); self.assertIn('FAKE claude', self.screen())
        self.enough(); self.see('● Answer to work'); self.see('CTRL+F'); self.assertEqual(self.answers('work'), 1)

    def test_own_screen_that_does_not_open(self):
        """The screen would only blink then, so it has to say why."""
        i = 'dead' + A[4:]
        self.chat(i, 'you: broken chat', entry='sdk-cli')
        self.open('deadaaaa'); self.see('CTRL+F'); self.keys('C-f'); s = self.see('stopped with an error (1)'); self.assertIn('No conversation found', ' '.join(s.split())); self.assertIn('❯ broken chat', s)

    def test_question_of_the_first_time(self):
        os.makedirs(self.home + '/.config/andchat/args')
        with open(f'{self.home}/.config/andchat/args/{A}', 'w') as h: h.write('["--permission-mode", "bypassPermissions"]')
        self.open('aaaaaaaa'); self.see('● first answer'); self.keys('C-f'); s = self.see('WARNING'); self.assertIn('asks this only once', s); self.type('no\r'); self.assertIn('"Yes, I accept"', ' '.join(self.see('Not opened').split()))
        self.keys('C-f'); self.see('WARNING'); self.type('yes\r'); self.see('FAKE claude'); self.type('/exit\r'); self.see('CTRL+F'); self.assertNotIn('Not opened', self.screen())
        self.keys('C-f'); s = self.see('FAKE claude'); self.assertNotIn('only once', s)

    def test_nothing_blinks(self):
        """Only what changed is written, over what was there. A line that is cleared first blinks."""
        room, sent = self.room(), []
        room.write, room.busy, room.since = sent.append, 'busy', time.time()
        room.paint(); room.paint(); room.since -= 5; room.paint(); room.say('A note'); room.paint(); room.paint(['a new line'])
        self.assertEqual(len(sent), 4); self.assertIn('CTRL+F', sent[0]); self.assertIn('Working', sent[1]); self.assertNotIn('CTRL+F', sent[1]); self.assertIn('A note', sent[2]); self.assertIn('a new line', sent[3])
        for t in sent: self.assertNotIn('\033[2K', t); self.assertNotIn('\033[J', t[:-40])

    def test_buttons_stay_where_they_are(self):
        """Also when Claude is done, or when a note goes away. Else you would tap the wrong one."""
        room = self.room()
        room.write, room.h = lambda t: None, 30
        def place(name): return next((len(room.shown[0]) - n, l.index(name)) for n, (l, _) in enumerate(room.shown[0]) if name in l)
        room.paint(); chats = place('Chats')
        room.busy, room.since = 'busy', time.time(); room.say('A note'); room.paint(); lines = len(room.shown[0]); self.assertEqual(place('Chats'), chats)
        room.esc = time.time(); room.paint(); self.assertEqual((len(room.shown[0]), place('Chats')), (lines, chats)); self.assertIn('Really stop?', room.shown[0][-1][0])
        room.busy, room.hint = 0, ''; room.paint(); self.assertEqual((len(room.shown[0]), place('Chats')), (lines, chats))
        room.paint(['one', 'two']); self.assertEqual(len(room.shown[0]), lines - 2); room.paint(['more'] * 9); self.assertEqual(len(room.shown[0]), 5)

    # the list of commands
    def test_commands(self):
        """"/" shows them all. Tap one or press ENTER to fill it in, once more to run it. The chat under the list comes back."""
        p = self.andcode(A)
        self.chat(A, *(x for n in range(20) for x in (f'you: question {n}', f'claude: answer {n}')), entry='sdk-cli')
        self.open('aaaaaaaa', FAKE_THINK='1'); before = self.see('⇄ AndCode'); self.type('/'); self.see('Getting the commands'); s = self.see(' /clear')
        s = self.see(' /add-dir '); self.assertRegex(self.see('of 42 ──'), r'── 1-\d+ of 42 ──'); self.assertNotIn('_inner', s); self.assertNotIn('/agents', s); self.assertNotIn('answer 19', s)
        self.type('co'); s = self.gone('/clear'); self.assertEqual(re.findall('^ (/[a-z]+)', s, re.M), ['/compact', '/context', '/config', '/copy']); self.assertIn('answer 17', s)
        self.keys('Escape'); s = self.gone('/compact'); self.assertIn('❯ /co\n', s); self.assertIn('● answer 19', s); self.keys('C-u'); self.until(lambda: self.screen() == before, 'the same screen as before')
        self.type('/squ'); self.see(' /compact (squeeze)'); self.keys('BSpace', 'BSpace', 'BSpace'); self.type('con'); self.gone('squeeze'); self.tap(' /context'); self.see('❯ /context'); self.tap(' /config'); self.see('❯ /config  key=value'); self.see("opens it in Claude Code's own")
        self.keys('Up'); self.see('❯ /con\n'); self.tap(' /context'); s = self.see('tap it again'); self.assertNotIn('context"', self.saved()); time.sleep(0.8); self.tap(' /context'); self.see('● Answer to /context')
        self.type('/comp\r'); self.see('❯ /compact  [what to keep]'); time.sleep(0.5); self.assertNotIn('compact', self.saved()); self.keys('Enter'); self.see('● Answer to /compact')
        self.type('/context\r'); self.until(lambda: self.answers('/context') == 2, 'the second one at once'); self.until(lambda: p.shown()[-2:] == ['Answer to /context', 'success'], p.shown()); self.assertEqual(self.answers('/compact'), 1)
        self.type('/workspace/x is broken\r'); self.see('● Answer to /workspace/x is broken')

    def test_what_can_follow_a_command(self):
        self.andcode(A)
        self.open('aaaaaaaa'); self.see('⇄ AndCode'); self.type('/eff'); self.tap(' /effort'); s = self.see(' high'); self.assertIn('❯ /effort  <low|high|max>', s); self.assertIn('── Tap one ─', s)
        self.tap(' high'); self.see('❯ /effort high'); self.keys('Enter'); self.see('● Answer to /effort high'); self.type('/model\r'); self.assertIn('Haiku · Fast', self.see(' haiku')); self.type('h\r'); self.see('❯ /model haiku'); self.keys('Enter'); self.see('● Answer to /model haiku')

    def test_command_of_claude_codes_own_screen(self):
        p = self.andcode(A)
        self.open('aaaaaaaa'); self.see('⇄ AndCode'); self.type('/resu'); self.see(' /resume'); self.keys('Enter'); self.see("opens it in Claude Code's own"); self.keys('Enter'); self.see('BEGINS WITH /resume'); self.type('/exit\r'); self.see('CTRL+F')
        p.write('work 60'); self.see('Running…'); self.type('/copy 2\r'); self.see('opens when Claude is done'); self.enough(); self.see('BEGINS WITH /copy 2'); self.type('/exit\r'); self.see('CTRL+F'); self.keys('C-f'); s = self.see('FAKE claude'); self.assertNotIn('BEGINS', s)
        self.type('/exit\r'); self.see('CTRL+F'); self.type('/config a=b\r'); self.see('● Answer to /config a=b'); self.type('/exit\r'); self.see('LEFT 0'); self.assertNotIn('"/exit"', self.saved())

    def test_swipe_in_the_list(self):
        """It scrolls the list while that is open, and the chat otherwise."""
        def tmux(what): return subprocess.run(['tmux', 'display-message', '-p', '-t', 'chat-aaaaaaaa', what], env=self.env, capture_output=True, text=True).stdout.strip()
        self.open('aaaaaaaa'); self.see('● first answer'); self.type('/'); self.see(' /add-dir'); self.see('of 42 ──'); self.keys('Up'); s = self.see('/my-skill'); self.assertIn('-42 of 42', s); self.keys('Down'); self.see(' /add-dir')
        self.type('\033[<65;9;9M' * 6); s = self.gone(' /add-dir'); self.assertRegex(s, '── 13-'); self.assertEqual(tmux('#{pane_in_mode}'), '0'); self.type('\033[<64;9;9M' * 9); self.see('── 1-')
        self.type('\033[<65;9;9M' * 99); self.see('/my-skill')
        self.tap('/my-skill', 2); self.see('❯ /my-skill'); s = self.see('of mine. Something'); self.assertGreater(len(re.findall('of mine', s)), 3, 'all about it'); time.sleep(0.6); self.assertEqual((tmux('#{pane_in_mode}'), 'my-skill"' in self.saved()), ('0', False), 'a double tap is one tap')
        self.keys('C-u'); self.gone('/my-skill'); time.sleep(1.3); self.type('\033[<64;9;9M'); self.until(lambda: tmux('#{pane_in_mode}') == '1', 'tmux to scroll the chat')
        self.type('/'); self.see(' /add-dir'); self.assertEqual(tmux('#{pane_in_mode}'), '0', 'back at the end')

    def test_commands_are_asked_for_once(self):
        """That takes some seconds and memory. Again only when something changed: then new ones show up, and old ones are gone."""
        def asked():
            with open(self.home + '/.claude/asked-for-commands') as h: return h.read().split()
        def again(): self.keys('C-u', 'C-q'); self.see('LEFT 0'); self.cmd('close', 'aaaaaaaa'); self.outer('kill-server'); self.open('aaaaaaaa'); self.see('● first answer'); self.type('/'); return self.see(' /clear')
        self.open('aaaaaaaa'); self.see('● first answer'); self.type('/'); self.see(' /clear'); self.see('of 42 ──'); self.type('comp'); self.see(' /compact'); self.assertEqual(asked(), ['told', 'listed']); self.assertNotIn('00000000', self.cmd('list').stdout)
        self.assertIn('of 42 ──', again()); time.sleep(1); self.assertEqual(asked(), ['told', 'listed'])
        for d in ('commands', 'newer'): os.makedirs(f'{self.home}/.claude/{d}')
        self.assertNotIn('Getting', again()); self.see(' /brand-new'); self.see('of 40 ──'); self.type('co'); s = self.gone(' /clear'); self.assertNotIn('/copy', s); self.assertIn('/compact', s); self.assertEqual(asked(), ['told', 'listed'] * 2)
        self.until(lambda: not [p for p in self.started() if '00000000-' in running_as(p)], 'those Claudes to end'); self.assertEqual([f for f in os.listdir(self.dir + '/run') if 'aaaa' not in f], [])

    def test_commands_on_a_new_phone(self):
        """Claude Code's own screen was never used there, so it would begin with questions."""
        self.open('aaaaaaaa', FAKE_NEW='1'); self.see('● first answer'); self.type('/'); self.see(' /clear'); self.see(' /add-dir'); self.assertFalse(os.path.exists(self.home + '/.claude.json'))

    def test_commands_without_an_answer(self):
        """Claude cannot start: then it does not tell them either. You can still write."""
        room = self.room(); room.write, room.w, room.h = lambda t: None, 48, 30
        with unittest.mock.patch.dict(os.environ, PATH=self.work): room.put('/'); room.paint(); self.until(lambda: not room.teller or room.listen_teller(), 'the end of it')
        room.paint(); self.assertEqual([x[1] for x in room.found], ['/exit']); self.assertIn('/exit', ''.join(l for l, _ in room.shown[0]))

    def test_command_that_claude_does_not_tell(self):
        """It says that this one works only in its own screen. So that opens, but not for what you write in AndCode."""
        p = self.andcode(A)
        self.open('aaaaaaaa'); self.see('⇄ AndCode'); self.type('/hidden now\r'); self.see('BEGINS WITH /hidden now'); self.type('/exit\r'); self.see('CTRL+F')
        self.type('/background\r'); self.see("● /background isn't available"); p.write('/hidden'); self.see("● /hidden isn't available"); time.sleep(3); self.assertIn('CTRL+F', self.screen())

    def test_clear_starts_a_new_chat(self):
        """The same Claude goes on with it, so AndCode and the tab do too."""
        p = self.andcode(A)
        self.open('aaaaaaaa'); self.see('⇄ AndCode'); self.type('/clear\r'); s = self.see('This is a new chat'); self.assertNotIn('first answer', s); self.until(lambda: self.tabs() == ['chat-c1eaaaaa'], 'the tab with another name')
        self.type('hello\r'); self.see('● Answer to hello'); self.until(lambda: p.shown()[-2:] == ['Answer to hello', 'success'], p.shown()); p.write('from andcode'); self.see('● Answer to from andcode'); self.assertNotIn('hello', self.saved())
        with open(self.home + '/.config/andchat/args/c1ea' + A[4:]) as h: self.assertEqual(json.load(h), ['--permission-mode', 'acceptEdits'], 'the same settings')
        self.keys('C-q'); self.see('LEFT 0'); self.assertEqual(len(glob.glob(self.home + '/.claude/sessions/*.json')), 1); self.assertIn('first question', self.cmd('list').stdout)
        self.outer('kill-server'); self.open('c1eaaaaa'); self.see('❯ hello'); self.assertEqual(self.tabs(), ['chat-c1eaaaaa'])

    def test_clear_without_andcode(self):
        """Its Claude comes later, and has said nothing yet. It ends, and AndCode hears which chat it is now."""
        os.unlink(self.home + '/.claude/settings.json')
        self.open('aaaaaaaa'); self.see('● first answer'); self.type('work 60\r'); self.see('Running…'); p = self.andcode(A); self.see('⇄ AndCode'); self.enough(); self.see('● Answer to work 60')
        self.type('/clear\r'); self.see('This is a new chat'); self.until(lambda: p.poll() is not None, "AndCode's Claude to end"); self.type('hello\r'); self.see('● Answer to hello')
        with open(self.dir + '/andcode-0') as h: self.assertEqual(json.loads(h.read().split('\n')[-2]), {'type': 'result', 'subtype': 'success', 'is_error': False, 'session_id': 'c1ea' + A[4:]})

    def test_commands_in_andcodes_terminal(self):
        self.terminal('aaaaaaaa'); self.type('/\r'); s = self.see('Type one of them'); self.assertIn('/my-skill  Something', s); self.assertNotIn('/workflows', s); self.until(lambda: os.path.exists(self.home + '/.config/andchat/commands.json'), 'the whole list'); time.sleep(1); self.type('/comp\r'); self.see('/compact  Free up'); self.type('/resume\r'); self.see('works only in')
        self.type('/compact\r'); self.see('● Answer to /compact'); self.assertEqual(self.saved().count('"text":"/'), 1); self.type('/exit\r'); self.see('LEFT 0')

    def test_only_the_chat_stays_behind(self):
        """Whatever comes and goes under it. A small terminal of our own follows what is written, on screens of many sizes."""
        room, text = self.room(), re.compile(r'\033\[(\??)([0-9;]*)([A-Za-z])|\r|\n|([^\033\r\n]+)')
        rows, y, x, h, plain = [''], 0, 0, 27, lambda t: re.sub(r'\033\[[0-9;]*[mK]', '', t).rstrip()
        def write(t):
            nonlocal rows, y, x
            for m in text.finditer(t):
                private, n, c, s = m.groups()
                if s:
                    self.assertLessEqual(x + len(s), room.w); row = rows[y].ljust(x); rows[y], x = row[:x] + s + row[x + len(s):], x + len(s)
                elif m[0] == '\r': x = 0
                elif m[0] == '\n':
                    y += 1
                    if y == len(rows): rows.append('')
                elif c == 'A': y -= int(n); self.assertGreaterEqual(y, len(rows) - h, 'above the screen')
                elif c == 'C': x += int(n)
                elif c == 'J' and n: rows, y, x = [''], 0, 0
                elif c in 'JK' and not private: rows[y] = rows[y][:x]; rows[y + 1:] = rows[y + 1:] if c == 'K' else []
        def repaint(): room.above, room.shown, room.tail, room.under = 0, None, [], 0; write('\033[2J'); room.paint(list(chat))
        room.write, room.repaint, room.loaded, known = write, repaint, time.time() + 999, [[f'job-{n:02}' + '-is-long' * (n % 5), [], '', 'About it ' * (n % 9), [], True] for n in range(40)]
        room.commands = self.module('/andcode/andchat-room').every(known + [['effort', ['level'], '<low|high>', 'Level', [['low', ''], ['high', 'much']], True], ['compact', [], '[what]', 'Free up ' * 20, [], True]], [['add-dir', 'Add a folder']])
        for seed in range(6):
            r, chat, room.text, room.hint, room.busy, room.asks = random.Random(seed), [], '', '', 0, []
            room.w, room.h = r.choice((30, 48, 56, 90)), h; repaint()
            for step in range(200):
                new, do = [], r.randrange(9)
                if do < 2: new = [f'line {len(chat) + k}' for k in range(r.choice((1, 2, 5, 40)))]; chat += new
                elif do == 2: room.text = r.choice(('', '/', '/j', '/job-0', '/co', '/compact ', '/effort ', '/zzz', 'hello ' * 30, '/x\ny')); room.cur = len(room.text)
                elif do == 3: room.busy, room.since = r.choice((0, 'busy')), time.time(); room.chat.steps = {k: ('Bash', {'command': 'x'}, time.time()) for k in range(r.randrange(3))}
                elif do == 4: room.say('A note ' * r.randrange(20))
                elif do == 5: room.asks = [] if room.asks else [('r', 'AskUserQuestion', {'questions': [{'question': 'Which one?', 'options': [{'label': 'Option'}] * r.randrange(1, 6)}]})]
                elif do == 6:  # the keyboard opens or closes: like tmux, first the lines under the cursor go, then those at the top
                    was, h = h, r.choice((12, 15, 27, 53)); del rows[max(h, y + 1, len(rows) - max(0, was - h)):]
                    with unittest.mock.patch('os.get_terminal_size', lambda *_: (room.w, h)): room.resized()
                elif room.found: room.key(r.choice(('\033[A', '\033[B', '\033[<A', '\033[<B', '\t', '\033'))) if do == 7 else room.fill(r.randrange(len(room.found)))
                room.paint(new)
                want = [plain(l) for l in chat[:len(chat) - room.under] + [l for l, _ in room.shown[0]]]
                self.assertEqual([l.rstrip() for l in rows], want, (seed, step)); self.assertEqual(y, len(chat) - room.under + room.above); self.assertLessEqual(len(room.shown[0]), h)

    def test_terminal_chat_goes_to_andcode(self):
        """A chat from a terminal is in Claude Code's own screen, until you write in it in AndCode."""
        self.chat(B, 'you: from a terminal')
        self.open('bbbbbbbb'); self.see('FAKE claude'); self.type('more\r'); self.see('SAID more')
        p = self.andcode(B); p.write('from andcode'); s = self.see('● Answer to from andcode'); self.assertIn('● Answer to more', s); self.assertIn('Answer to more', p.shown())

    def test_messages_that_waited_long(self):
        """Claude reads all of them at once and is done by then. AndCode has to get every one."""
        room, shown = self.room(), []
        room.chat.path = f'{self.home}/.claude/projects/fake/{A}.jsonl'; room.chat.recent(9)
        room.app, room.busy, room.sent = {'pid': 0}, 'busy', [(t, time.time() - 60, False) for t in ('one', 'two', 'three')]
        room.look = lambda: (setattr(room, 'busy', 0), room.idle()); room.to_app = lambda *lines: shown.extend(lines) or True
        self.chat(A, 'you: first question', 'claude: first answer', 'you: one', 'you: two\nthree', entry='sdk-cli')
        room.follow()
        self.assertEqual([d['message']['content'][0]['text'].split(':** ')[1] for d in shown[:-1]], ['one', 'two\n> three']); self.assertEqual(shown[-1]['type'], 'result'); self.assertEqual(room.sent, [])

    def test_question(self):
        self.open('aaaaaaaa'); self.see('● first answer'); self.type('ask\r'); s = self.see('Tap an answer'); self.assertIn('? Which color?', s); self.assertIn('2  Blue  cold', s)
        time.sleep(0.8); self.type('2\r'); self.see('● You chose Blue'); self.type('ask\r'); self.see('Tap an answer'); time.sleep(0.8); self.tap('Red'); self.see('● You chose Red')

    def test_andcodes_terminal(self):
        """That one cannot show a full screen: the same thing line by line."""
        self.env.pop('SSH_CONNECTION')
        p = self.andcode(A)
        self.open('aaaaaaaa', CLAUDE_CODE_DISABLE_ALTERNATE_SCREEN='1'); self.see('live. Type a message'); self.type('hello\r'); self.see('● Answer to hello'); p.write('from andcode'); self.see('❯ from andcode')
        self.see('● Answer to from andcode'); self.keys('C-c'); self.see('LEFT'); self.assertEqual(self.tabs(), []); self.assertIsNone(p.poll())

    def test_termux_first_then_andcodes_terminal(self):
        """Two windows on one chat. The second one comes and goes, and the first one goes on taking care of the chat."""
        p = self.andcode(A)
        self.open('aaaaaaaa'); self.see('⇄ AndCode'); self.terminal('aaaaaaaa')
        self.type('from the second\r'); self.see('● Answer to from the second'); self.at = 'o'; self.see('● Answer to from the second'); self.type('from the first\r'); self.see('● Answer to from the first')
        self.at = 't'; s = self.see('● Answer to from the first'); self.assertEqual(s.count('from the second'), 2, 'what you typed there is not shown twice'); self.keys('C-c'); self.see('LEFT 0')
        self.at = 'o'; self.keys('C-f'); self.see('FAKE claude'); self.type('own screen\r'); self.see('SAID own screen'); time.sleep(1.5)
        p.write('from andcode'); self.see('● Answer to from andcode'); self.assertEqual([self.answers(x) for x in ('from the second', 'from the first', 'own screen', 'from andcode')], [1] * 4)
        self.until(lambda: p.shown()[-2:] == ['Answer to from andcode', 'success'], p.shown()); self.assertIn('> 💬 **You, in the terminal:** own screen', p.shown())

    def test_andcodes_terminal_first_then_termux(self):
        """The tab takes over, and the Terminal goes on as a window. The other way round when the tab is closed."""
        p = self.andcode(A)
        self.terminal('aaaaaaaa'); self.type('one\r'); self.see('● Answer to one')
        self.at = 'o'; self.open('aaaaaaaa'); self.see('⇄ AndCode'); self.see('● Answer to one'); self.type('two\r'); self.see('● Answer to two')
        self.at = 't'; self.see('❯ two'); self.see('● Answer to two'); self.type('three\r'); self.see('● Answer to three')
        self.at = 'o'; self.see('● Answer to three'); self.assertEqual(self.cmd('close', 'aaaaaaaa').returncode, 0); self.see('LEFT 0')
        self.at = 't'; self.type('four\r'); self.see('● Answer to four'); p.write('from andcode'); self.see('● Answer to from andcode')
        self.assertEqual([self.answers(x) for x in ('one', 'two', 'three', 'four', 'from andcode')], [1] * 5)
        self.until(lambda: [x[-5:] for x in p.shown() if x.startswith('> ')] == ['* one', '* two', 'three', ' four'], p.shown())

    def test_first_words_after_the_other_window_closed(self):
        """This one takes care of the chat now, and has to find AndCode's Claude before it sends anything."""
        p, room = self.andcode(A), self.room()
        def answered():
            if select.select([room.door], [], [], 0)[0]: room.visitor()  # the hook of AndCode's Claude
            return self.answered_by('hello')
        room.enter('hello'); self.assertEqual(self.until(answered, 'the answer'), p.pid); self.until(lambda: p.shown()[-2:] == ['Answer to hello', 'success'], p.shown())

    def test_andcodes_claude_starts_slowly(self):
        """The terminal gets an answer meanwhile. AndCode's Claude does not know that one, so it must not go on with the chat."""
        self.open('aaaaaaaa'); self.see('● first answer'); p = self.andcode(A, slow=4); self.type('hello\r'); self.see('● Answer to hello')
        p.write('from andcode'); self.see('● Answer to from andcode'); self.assertEqual(self.answered_by('from andcode'), self.answered_by('hello'))
        self.until(lambda: p.shown()[-2:] == ['Answer to from andcode', 'success'], p.shown()); self.assertIn('Answer to hello', p.shown()); self.assertEqual(self.answers('from andcode'), 1)

    def test_status_file_that_cannot_be_read(self):
        """Claude is writing it right now. It is still there, so no second one may start."""
        p = self.andcode(A)
        self.open('aaaaaaaa'); self.see('⇄ AndCode'); open(f'{self.home}/.claude/sessions/{p.pid}.json', 'w').close(); time.sleep(2.5); self.type('hello\r'); self.see('● Answer to hello')
        self.assertEqual(self.answered_by('hello'), p.pid); self.until(lambda: p.shown()[-2:] == ['Answer to hello', 'success'], p.shown())

    def test_termux_joins_while_claude_works_in_andcodes_terminal(self):
        """That Claude cannot move to the tab before it is done. The tab shows it and passes on what you type."""
        self.terminal('aaaaaaaa'); self.type('work 60\r'); self.until(lambda: 'sleep 60' in self.saved(), 'the work to begin')
        self.at = 'o'; self.open('aaaaaaaa'); s = self.see('Working'); self.assertNotIn('another terminal', s); self.type('typed meanwhile\r'); self.see('❯ typed meanwhile')
        self.enough(); self.see('● Answer to typed meanwhile')
        self.at = 't'; self.see('❯ typed meanwhile'); self.see('● Answer to typed meanwhile'); time.sleep(2.5); self.keys('C-c'); self.see('LEFT 0')
        self.at = 'o'; self.type('alone now\r'); self.see('● Answer to alone now'); self.assertEqual([self.answers(x) for x in ('typed meanwhile', 'alone now')], [1, 1])

    def test_question_in_the_second_window(self):
        self.open('aaaaaaaa'); self.see('● first answer'); self.type('ask\r'); self.see('Tap an answer')
        self.terminal('aaaaaaaa'); s = self.see('Which color?'); self.assertIn('2  Blue', s); self.type('2\r'); self.see('● You chose Blue')
        self.at = 'o'; self.see('● You chose Blue'); self.assertNotIn('Which color', self.screen())

    def test_own_screen_in_the_first_window(self):
        """What you type in the second one closes Claude Code's own screen, so there is still only one Claude."""
        self.open('aaaaaaaa'); self.see('● first answer'); self.keys('C-f'); self.see('FAKE claude'); self.type('own screen\r'); self.see('SAID own screen')
        self.terminal('aaaaaaaa'); self.type('from the second\r'); self.see('● Answer to from the second'); self.assertEqual(len(glob.glob(self.home + '/.claude/sessions/*.json')), 1)
        self.at = 'o'; self.assertIn('❯ own screen', self.see('● Answer to from the second')); self.see('CTRL+F')

    def test_terminal_button(self):
        self.chat(B, 'you: an older chat', age=900)
        self.terminal('_button'); self.see('● first answer'); self.type('from the button\r'); self.see('● Answer to from the button'); self.keys('C-c'); self.see('LEFT 0'); self.outer('kill-server')
        self.codex(B, ('user', 'a codex chat'), age=0); self.env.pop('SSH_CONNECTION')  # that one cannot be shared
        self.open('_button', CLAUDE_CODE_DISABLE_ALTERNATE_SCREEN='1'); self.assertIn('a codex chat', self.see('view only')); self.outer('kill-server')
        os.utime(self.chat(A, 'you: first question', entry='sdk-cli')); self.agent(A)  # open as "claude" in some other terminal
        self.open('_button', CLAUDE_CODE_DISABLE_ALTERNATE_SCREEN='1'); self.assertIn('first question', self.see('view only')); self.outer('kill-server')
        self.open('aaaaaaaa', CLAUDE_CODE_DISABLE_ALTERNATE_SCREEN='1'); self.see('also open in another terminal')

    def test_without_a_tab_nothing_changes(self):
        p = self.andcode(A); p.write('hello'); self.until(lambda: p.shown() == ['Answer to hello', 'success'], p.shown())
        r = subprocess.run([ROOT + '/andcode/andchat-hook', 'prompt'], input=f'{{"session_id":"{A}","prompt":"x"}}', env={**self.env, 'ANDCODE_ANDROID_SESSION_ID': A}, capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, '', ''))

    def test_andcode_ended_the_space_of_the_tab(self):
        """Without its PRoot nothing can be opened or started. No errors on the screen then, and no Claude that is left over."""
        code = f"""import errno, os, runpy, sys
real = os.stat
def stat(*a, **k):
    if os.access({self.dir + '/gone'!r}, os.F_OK): raise OSError(errno.ENOSYS, 'Function not implemented')
    return real(*a, **k)
os.stat, sys.argv = stat, ['andchat-room', {A!r}]
runpy.run_path({ROOT + '/andcode/andchat-room'!r}, run_name='__main__')"""
        self.run_on_screen(sys.executable, '-IS', '-c', code); self.see('● first answer'); self.type('work 60\r'); self.see('Running…')
        with open(glob.glob(self.home + '/.claude/sessions/*.json')[0]) as h: own = json.load(h)['pid']
        open(self.dir + '/gone', 'w').close(); s = self.see('LEFT 0'); self.assertNotIn('rror', s); self.until(lambda: not running(own), 'its Claude to end')

    def test_lines_fit_the_screen(self):
        """Tables, code, changes and wide characters, on narrow and wide screens."""
        room = self.module('/andcode/andchat-room')
        text = '# Title\n| App | What |\n|---|---|\n| Moshi 日本語 | ' + 'words ' * 20 + '|\n\n- point ' + 'long ' * 20 + '\n```\n' + 'x' * 200 + '\n```\n**bold** `code` [link](https://example.com) 👍🏽 ' + '日本' * 40
        change = {'structuredPatch': [{'oldStart': 1, 'newStart': 1, 'lines': ['-old', '+new ' + 'x' * 99, '\tsame']}]}
        for item in (('you', text), ('claude', text), ('error', text), ('note', text), ('end', text), ('step', 'Bash', {'command': text}, text, False, None), ('step', 'Edit', {'file_path': '/a'}, '', False, change), ('step', 'Bash', {}, text, True, None)):
            for w in (24, 48, 100):
                for line in room.draw(item, w):
                    plain = re.sub(r'\033\[[0-9;]*[mK]', '', line)
                    self.assertLessEqual(room.size(plain), w, (item[0], w, plain)); self.assertNotRegex(plain, '[\x00-\x1f]')


class Agy(Phone):
    """Chats with agy, which has a Linux of its own. Here that is only another place, but nothing of it is read except by agy-door."""
    def setUp(self):
        super().setUp()
        os.makedirs(self.home + '/.gemini/config')
        shutil.copy(ROOT + '/andcode/agy-door', self.dir)  # not deeper in there: the path of a socket has a length limit, and PRoot makes it longer
        with open(self.home + '/.gemini/config/mcp_config.json', 'w') as h: json.dump({'mcpServers': {'andchat': {'command': self.dir + '/agy-door'}}}, h)

    def agy(self):
        """AndCode's agy. p.new(text) and p.write(chat, text) is you in AndCode, p.shown(chat) is what you see there."""
        out = open(f'{self.dir}/agy-{len(self.agents)}', 'w+')
        self.addCleanup(out.close)
        passes = subprocess.Popen(['cat'], stdin=subprocess.PIPE, stdout=out)
        p = subprocess.Popen([self.dir + '/bin/agy', 'acp', '--stdio'], stdin=subprocess.PIPE, stdout=passes.stdin, cwd=self.work, env=self.env)
        passes.stdin.close()
        self.agents.append(p)
        self.addCleanup(passes.wait)
        p.n = 0
        def said():
            with open(out.name) as h: return [json.loads(l) for l in h if l.endswith('\n')]
        def ask(method, wait=True, **params):
            p.n += 1
            p.stdin.write(json.dumps({'jsonrpc': '2.0', 'id': p.n, 'method': method, 'params': params}).encode() + b'\n'); p.stdin.flush()
            return wait and self.until(lambda: next((d for d in said() if d.get('id') == p.n and 'method' not in d), None), 'the answer to ' + method)
        def write(i, text): ask('session/prompt', False, sessionId=i, prompt=[{'type': 'text', 'text': text}])
        def start(text):
            i = ask('session/new', cwd=self.work, mcpServers=[])['result']['sessionId']; write(i, text)
            return i
        def shown(i): return [d['params']['update']['content']['text'] for d in said() if d.get('method') == 'session/update' and d['params']['sessionId'] == i and 'content' in d['params']['update']]
        p.ask, p.write, p.new, p.shown = ask, write, start, shown
        return p

    def row(self, i, **what):
        with sqlite3.connect(self.home + '/.gemini/antigravity-cli/conversation_summaries.db') as db:
            for k, v in what.items(): db.execute(f"update conversation_summaries set {k} = ?, last_modified_time = '2099-01-01 00:00:00+00:00' where conversation_id = ?", (v, i))
        db.close()

    def listed(self, text): return self.until(lambda: text in (out := self.cmd('list').stdout) and out, text)

    def test_list_search_and_preview(self):
        p = self.agy(); i = p.new('first question')
        s = self.listed('first question'); self.assertRegex(s, f'{i[-8:]}  just now    agy       first question')
        p.new('/plan Reply with a title of at most 6 words for a chat'); p.write(i, 'work 60'); s = self.listed('[working in AndCode]'); self.assertEqual(s.count('  agy  '), 1, s)
        self.assertIn('first question', self.cmd('Answer to first').stdout); self.assertIn('Answer to first question', self.cmd('_preview', i).stdout)
        self.row(i, title='A better name'); self.listed('A better name')
        with open(self.home + '/.gemini/helpers') as h: self.assertEqual([list(json.loads(l)['result']) for l in h], [['protocolVersion', 'capabilities', 'serverInfo'], ['tools']])
        p.kill(); p.wait(); self.until(lambda: not self.running('agy-door'), 'the helper to end too')
        s = self.cmd('list').stdout; self.assertIn('A better name', s); self.assertNotIn('[', s)  # its list still says that it works
        self.assertIn('Answer to first question', self.cmd('_preview', i).stdout)
        p = self.agy(); j = p.new('second question'); self.listed('second question')
        with sqlite3.connect(self.home + '/.gemini/antigravity-cli/conversation_summaries.db') as db: db.execute('delete from conversation_summaries where conversation_id = ?', (i,))
        db.close()
        self.until(lambda: 'A better name' not in self.cmd('list').stdout, 'the deleted chat to go'); self.assertIn('second question', self.cmd('list').stdout); self.assertTrue(j)

    def running(self, name): return subprocess.run(['pgrep', '-f', f'{self.dir}.*{name}'], capture_output=True, text=True).stdout

    def test_write_in_both_places(self):
        p = self.agy(); i = p.new('first question'); self.listed('first question')
        self.open(i); s = self.see('● Answer to first question'); self.assertIn('❯ first question', s); self.assertIn('⇄ AndCode', s); self.assertNotIn('Claude', s)
        self.type('from the terminal\r'); self.see('● Answer to from the terminal')
        self.until(lambda: p.shown(i)[-2:] == ['> 💬 **You, in the terminal:** from the terminal\n\n', 'Answer to from the terminal'], p.shown(i))
        p.write(i, 'from andcode'); self.see('● Answer to from andcode')
        self.assertIn('💻 *In the terminal, since you last wrote here:*\n\n> 💬 **You, in the terminal:** from the terminal\n\nAnswer to from the terminal\n\n---\n\n', p.shown(i))
        n = len(p.shown(i)); p.write(i, 'and again'); self.see('● Answer to and again'); self.assertEqual(p.shown(i)[n:], ['Answer to and again'], 'only once')
        p.write(i, 'work 60'); s = self.see('Running…'); self.assertIn('● run_command(sleep 60)', s); self.type('sent meanwhile\r'); self.see('❯ sent meanwhile'); time.sleep(1); open(self.home + '/enough', 'w').close()
        s = self.see('● Answer to sent meanwhile'); self.assertIn('⎿  worked', s); self.assertEqual(s.count('❯ sent meanwhile'), 1)
        self.keys('C-q'); self.see('LEFT 0'); self.assertEqual(self.tabs(), ['agy-' + i[-8:]]); self.assertIsNone(p.poll())

    def test_stop_and_questions(self):
        p = self.agy(); i = p.new('first question'); self.listed('first question'); self.open(i); self.see('● Answer to first'); self.assertNotIn('Stop', self.screen())
        p.write(i, 'work 60'); self.see('Running…'); self.tap('Stop '); self.tap('Really stop?'); s = self.see('Stopped. What should agy do instead?'); self.assertIn('Step was canceled', s)
        self.type('at once\r'); self.see('● Answer to at once')
        p.write(i, 'work 50'); self.see('sleep 50'); m = self.module(); m.agy(do='stop', id=i); t = time.time(); m.agy(do='say', id=i, text='while it stops'); self.see('● Answer to while it stops'); self.assertLess(time.time() - t, 6, 'not only the second try')
        p.write(i, 'ask'); s = self.see('? Which color?'); self.assertIn('needs you', self.cmd('list').stdout); time.sleep(0.8); self.tap(' Blue'); s = self.see('● Answer to Which color? Blue'); self.assertIn('● AskUserQuestion(Which color?)\n  ⎿  No answer here', s); self.gone('Tap an answer')
        self.type('ask\r'); self.see('Tap an answer'); time.sleep(1); self.type('Green, please\r'); self.see('● Answer to Which color? Green, please')

    def test_answers_that_are_not_in_the_chat(self):
        p = self.agy(); i = p.new('first question'); self.listed('first question'); self.open(i); self.see('● Answer to first')
        self.type('fail\r'); self.see('● agy: Error 429, Message: You have reached')
        self.type('/usage\r'); self.see('❯ /usage'); s = self.see('agy shows the answer to /usage only on'); self.assertIn('You have used 3%', p.shown(i)); self.assertEqual(p.shown(i).count('You have used 3%'), 1)
        self.type('/compact\r'); self.see('The chat was summarized'); time.sleep(6); self.assertNotIn('without an answer', self.screen())

    def test_agy_is_not_there(self):
        """It starts with your first message in AndCode. A chat that it did not load yet is loaded then."""
        p = self.agy(); i = p.new('first question'); self.listed('first question'); self.until(lambda: 'Answer to first' in self.cmd('_preview', i).stdout, 'the copy')
        p.kill(); p.wait(); self.open(i); s = self.see('● Answer to first'); self.assertNotIn('⇄', s)
        self.type('hello\r'); s = self.see('agy does not run right now. It starts when'); self.assertIn('❯ hello', s)
        p = self.agy(); j = p.new('another chat'); self.see('⇄ AndCode'); self.keys('Enter'); self.see('● Answer to hello'); self.assertEqual(p.shown(i)[-1], 'Answer to hello'); self.assertEqual(p.shown(j), ['Answer to another chat'])

    def test_commands(self):
        p = self.agy(); i = p.new('first question'); self.listed('first question'); self.open(i); self.see('● Answer to first')
        self.type('/'); s = self.see('/my-skill'); [self.assertIn(x, s) for x in ('/compact', '/goal', '/exit', 'About plan')]; self.assertNotIn('/config', s)
        self.type('go'); self.gone('/plan'); self.tap('/goal'); self.see('❯ /goal  <what>'); self.type('win\r'); self.see('● Answer to /goal win')
        open(self.home + '/.gemini/newer', 'w').close(); os.makedirs(self.work + '/.agents/skills')  # agy has other ones now
        self.type('/exit\r'); self.see('LEFT 0'); subprocess.run(['tmux', '-S', f'{self.dir}/tmux/tmux-{os.getuid()}/default', 'kill-server']); self.outer('kill-server')
        self.open(i); self.see('● Answer to first'); self.type('/'); s = self.see('/brand-new'); self.assertNotIn('/plan', s)

    def test_andcodes_terminal(self):
        """The button there opens the chat used last. Here that one is open in a tab too, so there are two windows on it."""
        p = self.agy(); i = p.new('first question'); self.listed('first question'); self.open(i); self.see('● Answer to first')
        self.terminal('_button'); self.see('● Answer to first'); self.type('from the button\r'); self.see('● Answer to from the button'); self.at = 'o'; self.see('● Answer to from the button')
        self.type('ask\r'); self.see('Tap an answer'); self.at = 't'; self.see('? Which color?'); time.sleep(0.8); self.type('2\r'); self.see('● Answer to Which color? Blue'); self.at = 'o'; self.see('● Answer to Which color? Blue'); self.gone('Tap an answer')
        self.at = 't'; self.type('/\r'); self.see('/my-skill'); self.keys('C-c'); self.see('LEFT 0'); self.at = 'o'; self.type('go on\r'); self.see('● Answer to go on')
        self.assertEqual([x for x in p.shown(i) if x.startswith('Answer')], [f'Answer to {x}' for x in ('first question', 'from the button', 'Which color? Blue', 'go on')])

    def test_new_version_of_the_helper(self):
        """After an update it goes on as the new one. agy does not notice."""
        p = self.agy(); i = p.new('first question'); self.listed('first question')
        with open(self.dir + '/new', 'w') as h, open(ROOT + '/andcode/agy-door') as old: h.write(old.read().replace("r['lost'] =", "r['newer'] = True; r['lost'] ="))
        os.chmod(self.dir + '/new', 0o755); before = self.running('agy-door'); os.replace(self.dir + '/new', self.dir + '/agy-door')
        m = self.module(); self.until(lambda: (m.agy(do='look') or {}).get('newer'), 'the new one'); self.assertEqual(self.running('agy-door'), before)
        p.write(i, 'go on'); self.until(lambda: 'Answer to go on' in self.cmd('_preview', i).stdout, 'the answer')
        self.assertFalse(os.path.exists(self.env['ANDCHAT_AGY'] + '/door.log'))


def free_port():
    """Below the numbers that the system gives to outgoing connections: one of those could take the port away again."""
    while True:
        port = random.randrange(20000, 32000)
        try:
            with socket.socket() as s: s.bind(('127.0.0.1', port)); return port
        except OSError: pass

def answers(port):
    try:
        with socket.create_connection(('127.0.0.1', port), 2) as s: return True
    except OSError: return False

def running_as(pid):
    try:
        with open(f'/proc/{pid}/cmdline') as h: return h.read()
    except OSError: return ''

def running(pid):
    try:
        with open(f'/proc/{pid}/stat') as h: return h.read().rsplit(')', 1)[1].split()[0] != 'Z'
    except OSError: return False


class Doors(Phone):
    """andchat-server on ports of its own."""
    def setUp(self):
        super().setUp()
        self.conf, self.ssh, self.web = self.home + '/.config/andchat', free_port(), free_port()
        os.makedirs(self.conf)
        with open(self.conf + '/ports', 'w') as h: h.write(f'SSH={self.ssh} WEB={self.web}\n')
        with open(self.conf + '/web-secret', 'w') as h: h.write('secret\n')
        self.env['ANDCHAT_EVERY'] = '2'

    def screen(self):
        """There is no screen here. When a test fails, the logs and what runs tell more."""
        look = 'tail -n 5 *.log *.pid ports; ps -o pid,args | grep -E "$1|$2"'
        return subprocess.run(['sh', '-c', look, 'sh', f'[:]{self.ssh} ', f'[ ]{self.web} '], cwd=self.conf, capture_output=True, text=True).stdout

    def pid(self, door):
        with open(f'{self.conf}/{door}.pid') as h: return int(h.read().split()[0])
    def server(self, *args): return subprocess.run(['sh', ROOT + '/andcode/andchat-server', *args], env=self.env, capture_output=True, text=True, timeout=30)

    def test_open_once(self):
        r = self.server()
        self.assertIn(f'SSH: on (127.0.0.1:{self.ssh})', r.stdout); self.assertNotIn('off', r.stdout)
        self.until(lambda: answers(self.ssh) and answers(self.web), 'both doors')
        first = self.pid('ssh'), self.pid('web')
        with open(self.conf + '/ssh.log', 'a') as h: h.write('x' * 300000)
        self.server(); self.assertEqual((self.pid('ssh'), self.pid('web')), first)
        answers(self.ssh); self.until(lambda: os.path.getsize(self.conf + '/ssh.log'), 'a new line in the log')
        with open(self.conf + '/ssh.log', 'rb') as h: log = h.read()
        self.assertEqual((log[:1], b'xx' in log, b'\0' in log), (b'[', False, False), 'the log is short again, without a hole')
        os.unlink(self.conf + '/ssh.pid'); os.unlink(self.conf + '/web.pid')  # as after an update from the first version
        self.server(); self.assertEqual((self.pid('ssh'), self.pid('web')), first)
        os.kill(first[0], 9); self.until(lambda: not answers(self.ssh), 'the closed door')
        self.server(); self.assertNotEqual(self.pid('ssh'), first[0]); self.assertEqual(self.pid('web'), first[1]); self.until(lambda: answers(self.ssh), 'the new door')

    def test_restart(self):
        self.server(); first = self.pid('ssh'), self.pid('web')
        r = self.server('restart'); self.assertNotIn('off', r.stdout, self.screen())
        self.assertFalse(set(first) & {self.pid('ssh'), self.pid('web')}); self.until(lambda: answers(self.ssh) and answers(self.web), 'both doors')

    def test_no_browser_door_without_a_secret(self):
        for left in ('', None):
            os.unlink(self.conf + '/web-secret') if left is None else open(self.conf + '/web-secret', 'w').close()
            r = self.server(); self.assertIn('SSH: on', r.stdout); self.assertIn('Browser: off', r.stdout); self.assertFalse(answers(self.web))
        with open(self.conf + '/web-secret', 'w') as h: h.write('made-up\n')
        r = self.server(); self.assertIn('Browser: on', r.stdout); self.assertNotIn('made-up', r.stdout)  # it is a secret

    def test_agy_gets_its_helper(self):
        """AndCode puts it into agy's settings when it is asked to. After agy has started it, that is only done again by hand."""
        helper = self.dir + '/bin/andcode-settings-mcp.py'
        def asked():
            if not os.path.exists(self.dir + '/asked'): return []
            with open(self.dir + '/asked') as h: return h.read().splitlines()
        def answer(text):
            with open(helper, 'w') as h: h.write(f"#!/bin/sh\ncat >>'{self.dir}/asked'\necho '{text}'\n")
            os.chmod(helper, 0o755)
        def stay():
            p = subprocess.Popen([ROOT + '/andcode/andchat-server', 'stay'], env=self.env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(1.5); p.kill(); p.wait()
        answer('{"id": 1, "result": {}}'); self.assertNotIn('agy', self.server().stdout); self.assertEqual(asked(), [], 'not without the helper')
        shutil.copy(ROOT + '/andcode/agy-door', self.dir)
        self.assertIn('its chats show up', self.server().stdout); q = json.loads(asked()[0])['params']
        self.assertEqual(q, {'name': 'mcp_server_add', 'arguments': {'name': 'andchat', 'command': [self.dir + '/agy-door'], 'agents': ['antigravity']}})
        stay(); self.assertEqual(len(asked()), 2); os.mkdir(self.dir + '/agy'); stay(); self.assertEqual(len(asked()), 2)
        answer('{"id": 1, "result": {"isError": true}}'); self.assertIn('did not answer', self.server().stdout); self.assertEqual(len(asked()), 3)

    def test_other_ports(self):
        """Also while the doors are open already. What keeps them open must not bring the old ports back."""
        stay = subprocess.Popen([ROOT + '/andcode/andchat-server', 'stay'], env=self.env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            self.until(lambda: os.path.exists(self.conf + '/web.pid') and answers(self.ssh) and answers(self.web), 'both doors')
            old, new = (self.ssh, self.web), (free_port(), free_port())
            with open(self.conf + '/ports', 'w') as h: h.write('SSH=%s WEB=%s\n' % new)
            self.ssh, self.web = new
            self.assertIn(f'SSH: on (127.0.0.1:{self.ssh})', self.server().stdout)
            self.until(lambda: answers(self.ssh) and answers(self.web), 'the new ports')
            time.sleep(5); self.assertEqual([answers(x) for x in (*old, *new)], [False, False, True, True])
        finally: stay.kill(); stay.wait()

    def test_leftovers_of_a_stopped_chat_are_replaced(self):
        """They keep the port but do nothing. No program can lose its PRoot in a test, so here a list says which ones did."""
        self.server(); first = self.pid('ssh'), self.pid('web')
        self.until(lambda: answers(self.ssh) and answers(self.web), 'both doors')
        with open(ROOT + '/andcode/andchat-server') as h: code = h.read()
        code, n = re.subn(r'(?m)^inside\(\) .*$', lambda m: 'inside() { case " %s %s " in *" $1 "*) return 1;; esac; }' % first, code)
        self.assertEqual(n, 1)
        r = subprocess.run(['sh', '-c', code, 'andchat-server'], env=self.env, capture_output=True, text=True, timeout=30)
        self.assertNotIn('off', r.stdout, r.stderr + self.screen())
        for door, port, old in (('ssh', self.ssh, first[0]), ('web', self.web, first[1])):
            self.assertNotEqual(self.pid(door), old); self.assertFalse(running(old)); self.until(lambda: answers(port), 'the new door')

    def test_watch(self):
        chat = subprocess.Popen(['sleep', '99'])
        try:
            subprocess.run(['sh', ROOT + '/andcode/andchat-server', 'quiet'], env={**self.env, 'CLAUDE_PID': str(chat.pid)}, timeout=10)
            watchers = lambda: subprocess.run(['pgrep', '-f', f'andchat-server watch {chat.pid}$'], capture_output=True, text=True).stdout.split()
            self.until(lambda: answers(self.ssh), 'the door', 40)
            self.assertEqual(len(watchers()), 1)
            old = self.until(lambda: os.path.exists(self.conf + '/ssh.pid') and self.pid('ssh'), 'its number', 5)
            os.kill(old, 9); self.until(lambda: not answers(self.ssh), 'the closed door'); self.until(lambda: answers(self.ssh), 'the door again', 25)
        finally: chat.kill(); chat.wait()
        self.until(lambda: not watchers(), 'the watch to end', 25)

    def test_stay(self):
        """The doors that AndCode opens when it starts. Chats leave them alone, and take over when they are gone."""
        start = lambda *a, **e: subprocess.Popen([ROOT + '/andcode/andchat-server', *a], env={**self.env, **e}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        stay, chat = start('stay'), subprocess.Popen(['sleep', '99'])
        try:
            self.until(lambda: os.path.exists(self.conf + '/web.pid') and answers(self.ssh) and answers(self.web), 'both doors')
            self.assertEqual(self.pid('stay'), stay.pid)
            self.assertEqual(start('stay').wait(10), 0, 'a second one is not needed')
            start('quiet', CLAUDE_PID=str(chat.pid)).wait(10)
            time.sleep(1); stay.kill(); stay.wait()
            os.kill(self.pid('ssh'), 9); self.until(lambda: not answers(self.ssh), 'the closed door')
            self.until(lambda: answers(self.ssh), 'the chat to open the door', 45)
        finally:
            for p in (stay, chat): p.kill(); p.wait()


class Pairing(Phone):
    def setUp(self):
        super().setUp()
        self.port = free_port()
        os.makedirs(self.home + '/.config/andchat')
        with open(self.home + '/.config/andchat/ports', 'w') as h: h.write(f'SSH=9 PAIR={self.port}\n')
        self.server = subprocess.Popen([sys.executable, '-I', ROOT + '/andcode/pair.py'], env=self.env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        self.line = next(l.strip() for l in self.server.stdout if 'curl' in l)
        self.termux = {'HOME': self.dir + '/termux', 'PREFIX': self.dir + '/com.termux/usr', 'PATH': self.env['PATH'], 'LANG': 'C.UTF-8'}
        os.makedirs(self.termux['HOME']); os.makedirs(self.termux['PREFIX'] + '/bin')

    def tearDown(self): self.server.kill(); self.server.wait(); self.server.stdout.close(); super().tearDown()
    def paste(self, line, **env): return subprocess.run(['bash', '-c', line], env={**self.termux, **env}, capture_output=True, text=True, timeout=60)

    @unittest.skipUnless(os.path.exists('/etc/dropbear/dropbear_ed25519_host_key'), 'needs the key that setup.sh makes')
    def test_one_line_connects(self):
        r = self.paste(self.line)
        self.assertIn('Ready. Type: andchat', r.stdout, r.stderr)
        with open(self.termux['HOME'] + '/.ssh/andchat_ed25519.pub') as a, open(self.home + '/.ssh/authorized_keys') as b: self.assertEqual(a.read(), b.read())
        with open(self.termux['HOME'] + '/.ssh/andchat_known_hosts') as h: self.assertRegex(h.read(), r'^\[127\.0\.0\.1\]:9 ssh-ed25519 AAAA\S+\n$')
        with open(self.termux['HOME'] + '/.termux/termux.properties') as h: self.assertIn('KEYBOARD', h.read())
        self.assertTrue(os.access(self.termux['PREFIX'] + '/bin/andchat', os.X_OK)); self.assertGreater(os.path.getsize(self.termux['HOME'] + '/.termux/font.ttf'), 10 ** 6)
        self.assertEqual(self.server.wait(10), 0); self.assertIn('Connected.', self.server.stdout.read())

    @unittest.skipUnless(os.path.exists('/etc/dropbear/dropbear_ed25519_host_key'), 'needs the key that setup.sh makes')
    def test_another_app_with_linux(self):
        with open(self.home + '/.config/andchat/web-secret', 'w') as h: h.write('x')
        self.assertIn('This is AndCode itself', self.paste(self.line, PREFIX='', HOME=self.home).stdout)
        r = self.paste(self.line, PREFIX='', SHELL='/usr/bin/zsh'); home = self.termux['HOME']
        self.assertIn('Open a new terminal and type: andchat', r.stdout, r.stderr); self.assertEqual(self.server.wait(10), 0)
        with open(home + '/.local/bin/andchat') as h: self.assertRegex(h.readline(), '^#!/.*bash\n$')
        with open(home + '/.zshrc') as h: self.assertIn('/.local/bin:$PATH', h.read())
        self.assertTrue(os.access(home + '/.local/bin/andchat', os.X_OK)); self.assertFalse(os.path.exists(home + '/.termux'))

    @unittest.skipUnless(os.path.exists('/etc/dropbear/dropbear_ed25519_host_key'), 'needs the key that setup.sh makes')
    def test_wrong_code_gets_nothing(self):
        base = f'127.0.0.1:{self.port}'
        self.assertIn('wrong or too old', self.paste(f'curl -sS {base}/abcdef | bash').stdout)
        self.assertEqual(self.paste(f'curl -s -o /dev/null -w "%{{http_code}}" --data-binary "{KEY}" {base}/abcdef/key').stdout, '404')
        self.assertFalse(os.path.exists(self.home + '/.ssh/authorized_keys'))
        self.paste(f'for i in $(seq 40); do curl -s {base}/x$i -m 2 >/dev/null || break; done'); self.assertEqual(self.server.wait(10), 1)

    @unittest.skipUnless(os.path.exists('/etc/dropbear/dropbear_ed25519_host_key'), 'needs the key that setup.sh makes')
    def test_own_settings_are_kept(self):
        os.makedirs(self.termux['HOME'] + '/.termux')
        for f, t in (('font.ttf', 'my font'), ('termux.properties', "extra-keys = [['A']]\n")):
            with open(f"{self.termux['HOME']}/.termux/{f}", 'w') as h: h.write(t)
        self.assertIn('Ready', self.paste(self.line).stdout)
        with open(self.termux['HOME'] + '/.termux/termux.properties') as h: self.assertEqual(h.read(), "extra-keys = [['A']]\n")
        with open(self.termux['HOME'] + '/.termux/font.ttf.before-andchat') as h: self.assertEqual(h.read(), 'my font')


class Termux(Phone):
    """The andchat command of Termux, with a stand-in for ssh."""
    def setUp(self):
        super().setUp()
        self.port = free_port()
        os.makedirs(self.home + '/.ssh'); os.makedirs(self.dir + '/usr/bin')
        with open(self.home + '/.ssh/andchat_known_hosts', 'w') as h: h.write(f'[127.0.0.1]:{self.port} ssh-ed25519 AAAA\n')
        self.env['PREFIX'] = self.dir + '/usr'
        # Without a terminal: the look why a connection broke, or the newest version of the command. With one: it breaks the first time.
        self.program('ssh', f"""case "$*" in *termux-andchat) echo "the newest"; exit;; *" -t "*) ;; *) exit 0;; esac
            case "$*" in *update*) exit 0;; esac
            [ ! -e {self.dir}/broke ] || {{ echo "CONNECTED $*"; read _; exit 3; }}
            touch {self.dir}/broke; printf '\\033[?1049h\\033[?1000h\\033[?1006h\\033[?25l\\033[2;9rFULL SCREEN'; sleep 1; exit 255""")

    def program(self, name, text):
        with open(f'{self.dir}/bin/{name}', 'w') as h: h.write('#!/bin/sh\n' + text + '\n')
        os.chmod(f'{self.dir}/bin/{name}', 0o755)

    def test_broken_connection(self):
        with socket.create_server(('127.0.0.1', self.port)):
            self.run_on_screen('bash', ROOT + '/termux/andchat', 'two words', 'x')
            self.see('FULL SCREEN'); s = self.see('CONNECTED')
            self.assertIn('Connection lost', s); self.assertNotIn('FULL SCREEN', s); self.assertIn("/usr/local/bin/andchat two\\ words x", s.replace('\n', ''))
            self.assertEqual(self.outer('display-message', '-p', '-t', 'o', '#{alternate_on} #{mouse_any_flag} #{cursor_flag} #{scroll_region_upper}').stdout, '0 0 1 0\n')
            self.keys('Enter'); self.see('LEFT 3')

    def test_waits_for_andcode(self):
        open(self.dir + '/broke', 'w').close(); self.program('am', f'echo "$*" >{self.dir}/am')
        self.run_on_screen('bash', ROOT + '/termux/andchat'); s = self.see('Tools > Terminal.')
        self.assertTrue(all(len(l) < 47 for l in s.split('\n')), s)  # no line is broken in the middle of a word
        self.keys('Enter'); self.until(lambda: os.path.exists(self.dir + '/am'), 'AndCode to be opened')
        with socket.create_server(('127.0.0.1', self.port)): self.see('CONNECTED')

    def test_update_renews_this_command(self):
        with socket.create_server(('127.0.0.1', self.port)):
            mine = shutil.copy(ROOT + '/termux/andchat', self.dir + '/usr/bin/andchat')
            self.run_on_screen('bash', mine, 'update'); self.see('LEFT 0')
        with open(mine) as h: self.assertRegex(h.read(), '^#!/.*/bash\nthe newest\n$')


class AndCodeTerminal(Phone):
    def test_numbered_list_without_tmux(self):
        self.chat(A, 'you: a question'); self.chat(B, 'you: b question', age=500)
        self.env.pop('SSH_CONNECTION')
        self.open(CLAUDE_CODE_DISABLE_ALTERNATE_SCREEN='1'); s = self.see('Number'); self.assertIn('2  b question', s); self.assertIn('3  Start a new', s)
        self.type('2\n'); self.see(f'FAKE claude {B}'); self.type('/exit\n'); self.until(lambda: self.screen().count('Number') == 2, 'the list again'); self.type('\n'); self.see('LEFT 0'); self.assertEqual(self.tabs(), [])


def run_all():
    """Every test in its own process, six at a time: a phone has the cores, and the tests mostly wait."""
    from concurrent.futures import ThreadPoolExecutor
    names = ['.'.join(t.id().split('.')[-2:]) for s in unittest.defaultTestLoader.loadTestsFromModule(sys.modules['__main__']) for t in s]
    def one(name): return name, subprocess.run([sys.executable, '-I', os.path.abspath(__file__), name], capture_output=True, text=True)
    bad = 0
    with ThreadPoolExecutor(6) as pool:
        for name, r in pool.map(one, names):
            print('ok  ' if r.returncode == 0 else 'FAIL', name, flush=True)
            if r.returncode: bad += 1; print(r.stderr)
    print(f'{len(names) - bad} of {len(names)} tests passed')
    return bad > 0

if __name__ == '__main__': sys.exit(run_all()) if len(sys.argv) == 1 else unittest.main()
