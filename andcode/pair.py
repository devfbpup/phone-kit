#!/usr/bin/python3 -I
"""Connects Termux, or another app with a Linux terminal, on this phone; setup.sh runs it. The other side gets its files here
and hands over its public key. An argument is how many minutes that is possible.
It listens on this phone only and answers nothing without the one-time code, so no other app can let itself in."""
import http.server, io, os, re, secrets, shutil, subprocess, sys, tarfile, textwrap, time

HERE = os.path.dirname(os.path.abspath(__file__))
TERMUX = os.path.dirname(HERE) + '/termux'
MINUTES, WRONG_TRIES = int(sys.argv[1]) if len(sys.argv) > 1 else 15, 30

def ports():
    try:
        with open(os.path.expanduser('~/.config/andchat/ports')) as h: own = dict(re.findall(r'\b(\w+)=(\d+)', h.read()))
    except OSError: own = {}
    return int(own.get('SSH', 8024)), int(own.get('PAIR', 8099))

def say(*lines):
    """Print with empty lines between, and without breaking words on a narrow screen."""
    width = min(shutil.get_terminal_size().columns, 100)
    for l in lines: print('\n' + (l if l.startswith(' ') else textwrap.fill(l, width)), flush=True)

def files():
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode='w:gz', compresslevel=1) as t:
        for f in ('andchat', 'JuliaMono-Regular.ttf', 'JuliaMono-LICENSE'): t.add(f'{TERMUX}/{f}', f)
    return out.getvalue()

def main():
    ssh, port = ports()
    code = ''.join(secrets.choice('abcdefghjkmnpqrstuvwxyz23456789') for _ in range(6))
    key = subprocess.run(['dropbearkey', '-y', '-f', '/etc/dropbear/dropbear_ed25519_host_key'], capture_output=True, text=True, check=True).stdout
    host_key = ' '.join(re.search(r'^(ssh-ed25519) (\S+)', key, re.M).groups())
    with open(TERMUX + '/setup.sh') as h: script = f"AT=http://127.0.0.1:{port}/{code}\nSSH_PORT={ssh}\nHOST_KEY='{host_key}'\n" + h.read()
    pages, left = {f'/{code}': script.encode(), f'/{code}/files': files()}, {'tries': WRONG_TRIES, 'done': False}

    class Page(http.server.BaseHTTPRequestHandler):
        timeout = 20
        def log_message(self, *args): pass
        def reply(self, status, body=b''):
            self.send_response(status)
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        def do_GET(self):
            if self.path in pages: return self.reply(200, pages[self.path])
            left['tries'] -= 1
            self.reply(404, b'echo "That code is wrong or too old. Run setup.sh in AndCode again."\n')  # its reader is bash
        def do_POST(self):
            if self.path != f'/{code}/key':
                left['tries'] -= 1
                return self.reply(404)
            text = self.rfile.read(min(int(self.headers.get('Content-Length') or 0), 4000)).decode('ascii', 'replace')
            r = subprocess.run([sys.executable, '-IS', HERE + '/andchat', 'addkey', text], capture_output=True, text=True)
            self.reply(400 if r.returncode else 200, (r.stdout + r.stderr).encode())
            left['done'] = r.returncode == 0

    try: server = http.server.HTTPServer(('127.0.0.1', port), Page)
    except OSError: sys.exit(f'Port {port} is in use. Is this setup still open in another terminal?')
    say('AndCode is ready. Now paste this line in Termux (or in Horus, or another app with a Linux terminal):', f'  curl -sS 127.0.0.1:{port}/{code} | bash',
        f'It works once, for {MINUTES} minutes. Leave this terminal open.',
        "An app that is only for SSH, like Moshi? Press Ctrl+C, then type: andchat addkey 'its public key'")
    end = time.time() + MINUTES * 60
    server.timeout = 5
    while not left['done']:
        if time.time() > end or left['tries'] <= 0: sys.exit('\nNobody connected. Run setup.sh again to get a new line.')
        server.handle_request()
    say('Connected. Type  andchat  there.', 'Leave this terminal open for now. From the next time AndCode starts, the connection opens by itself.')

if __name__ == '__main__':
    try: main()
    except KeyboardInterrupt: print()
