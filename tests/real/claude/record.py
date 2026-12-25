"""record.py SOCKET SESSION SECONDS: what tmux sends to a terminal app of 56x27, per moment. Counts what can be seen as blinking."""
import os, pty, sys, time, select, fcntl, termios, struct, re
sock, ses, secs = sys.argv[1], sys.argv[2], float(sys.argv[3])
pid, fd = pty.fork()
if not pid:
    os.environ['TERM'] = 'xterm-256color'; os.execvp('tmux', ['tmux', '-S', sock, 'attach', '-t', ses])
fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack('HHHH', 27, 56, 0, 0))
def read(s):
    end, got = time.time() + s, []
    while time.time() < end:
        if select.select([fd], [], [], .02)[0]: got.append((time.time(), os.read(fd, 65536)))
    return got
read(2.5); got = read(secs)
moments, last = [], 0
for t, d in got:
    if t - last > .15: moments.append(b'')
    moments[-1] += d; last = t
n = max(1, len(moments))
print(f'{len(moments)} updates in {secs:.0f} s, {sum(map(len, moments)) // n} bytes each, in {len(got) / n:.1f} pieces')
erase = lambda m: len(re.findall(rb'\033\[[0-2]?[JK]|\033\[\d*[PXLM]', m))
print('erasing commands per update:', [erase(m) for m in moments][:12], ' cursor hidden and shown:', [m.count(b'\033[?25l') for m in moments][:12])
big = [m for m in moments if erase(m) > 3 or b'?25l' in m]
print('bigger ones:', len(big)); print(big[0][:1500] if big else '')
os.close(fd)
