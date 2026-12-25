"""The list of commands ("/") on a screen of 56x26, with what the Claude Code on this phone tells: list.py [FOLDER]. Nothing is sent."""
import importlib.machinery, importlib.util, json, os, re, subprocess, sys, tempfile, time
sys.dont_write_bytecode = True
room = os.path.dirname(os.path.abspath(__file__)) + '/../../../andcode/andchat-room'
told, look = json.loads(subprocess.run([sys.executable, '-IS', room, 'commands', sys.argv[1] if sys.argv[1:] else os.getcwd()], capture_output=True, text=True).stdout.splitlines()[-1])  # the first line comes sooner, but without those of Claude Code's own screen
os.environ['HOME'] = tempfile.mkdtemp()  # nothing of yours from here on
l = importlib.machinery.SourceFileLoader('room', room); M = importlib.util.module_from_spec(importlib.util.spec_from_loader('room', l)); l.exec_module(M)
r = M.Room('x' * 36); r.commands = M.every(told, look); r.loaded = time.time() + 999; r.w, r.h = 56, 26; r.write = lambda t: None; r.tail = ['chat'] * 60
print(len(told), 'told by Claude,', len(look), 'in the list of its own screen,', len(r.commands), 'here')
def show(t, picked=None, down=0):
    r.text, r.cur, r.word, r.picked = t, len(t), None, 0; r.suggest(); r.paint()
    for _ in range(down): r.key('\033[<B')
    if picked is not None: r.fill(picked)
    r.paint(); print('-----', repr(t)); print('\n'.join(re.sub(r'\033\[[0-9;]*[mK]', '', x).rstrip() for x, _ in r.shown[0]))
show('/'); show('/', down=36); show('/co', 1); show('/model '); show('/nothing-like-this')
os.rmdir(os.environ['HOME'])
