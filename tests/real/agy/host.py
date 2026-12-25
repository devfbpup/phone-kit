"""AndCode's side: the real agy in a PRoot of its own. real.py tells it through a port what to do. See run.sh."""
import json, os, shutil, socketserver, subprocess, threading, time
env = json.load(open('/content/env.json')); H = env['HOME'] = '/content/h5'; W = '/content/ws'
for d in (H, W): shutil.rmtree(d, ignore_errors=True)
os.makedirs(H + '/.gemini/antigravity-cli'); os.makedirs(H + '/.gemini/config'); os.makedirs(W + '/.andchat')
s = json.load(open('/content/h3/.gemini/antigravity-cli/settings.json')); s['trustedWorkspaces'] = ['/workspace']; json.dump(s, open(H + '/.gemini/antigravity-cli/settings.json', 'w'))
shutil.copy('/content/agy-door', W + '/.andchat/agy-door'); os.chmod(W + '/.andchat/agy-door', 0o755)
json.dump({'mcpServers': {'andchat': {'command': '/workspace/.andchat/agy-door', 'args': []}}}, open(H + '/.gemini/config/mcp_config.json', 'w'))
P = ['/content/dl/proot', '--kill-on-exit', '-0', '-r', '/content/deb12', '-b', '/dev', '-b', '/proc', '-b', '/sys', '-b', '/content/a', '-b', H, '-b', W + ':/workspace', '-w', '/workspace', '/content/a/agy']  # Debian 12, like on a phone
got, box = [], {}
def start():
    p = box['p'] = subprocess.Popen(P + ['acp', '--stdio'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env)
    def read():
        for l in p.stdout: got.append(json.loads(l))
    threading.Thread(target=read, daemon=True).start()
def put(d): box['p'].stdin.write(json.dumps({'jsonrpc': '2.0', **d}).encode() + b'\n'); box['p'].stdin.flush()
class Visitor(socketserver.StreamRequestHandler):
    def handle(self):
        q = json.loads(self.rfile.readline()); r = {}
        if q['do'] == 'start': start()
        if q['do'] == 'kill': box['p'].kill(); box['p'].wait()
        if q['do'] == 'put': put(q['d'])
        if q['do'] == 'said': r = got
        if q['do'] == 'title': r = subprocess.run(P + ['--mode', 'plan', '--print', 'Reply with a title of at most 6 words for a chat that starts with the following message.\n\nhello'], env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=30).stdout
        if q['do'] == 'ps': r = subprocess.run('ps -eo pid,ppid,rss,etime,args | grep -E "agy" | grep -v grep | cut -c1-130', shell=True, capture_output=True, text=True).stdout
        self.wfile.write(json.dumps(r).encode() + b'\n')
class S(socketserver.ThreadingTCPServer): allow_reuse_address = True; daemon_threads = True
S(('127.0.0.1', 9920), Visitor).serve_forever()
