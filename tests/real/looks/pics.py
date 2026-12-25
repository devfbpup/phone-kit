"""Pictures of the list of commands, with the stand-in for Claude from the tests: pics.py FOLDER"""
import importlib.machinery, importlib.util, os, subprocess, sys, time
sys.dont_write_bytecode = True; here, to = os.path.dirname(os.path.abspath(__file__)), os.path.abspath(sys.argv.pop(1))
l = importlib.machinery.SourceFileLoader('t', here + '/../../test_andchat.py'); T = importlib.util.module_from_spec(importlib.util.spec_from_loader('t', l)); l.exec_module(T)
class X(T.OneChat):
    def runTest(self): pass
x = X(); x.setUp()
def pic(n):
    with open(f'{to}/{n}.txt', 'w') as h: h.write(x.outer('capture-pane', '-e', '-p', '-N', '-t', 'o').stdout)
    subprocess.run([sys.executable, here + '/draw.py', f'{to}/{n}.txt', f'{to}/{n}.png'])
try:
    p = x.andcode(T.A)
    x.chat(T.A, 'you: what is in the list?', 'claude: Here is **what** it does:\n\n- `one` thing\n- another thing that is a bit longer than one line on this phone\n\nAnything else?', 'you: ok', 'claude: Done. The chat is saved.', 'you: more', 'claude: Fine.', entry='sdk-cli')
    x.open('aaaaaaaa', size=(56, 27)); x.see('⇄ AndCode'); x.type('/'); x.see(' /clear'); time.sleep(.3); pic(1)
    x.tap(' /compact'); x.see('tap it again'); time.sleep(.3); pic(2)
    x.keys('C-u'); x.gone('tap it again'); x.type('/effort\r'); x.see('Tap one'); x.keys('Down', 'Down'); time.sleep(.5); pic(3)
finally: x.tearDown(); x.doCleanups()
