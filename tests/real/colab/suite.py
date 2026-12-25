"""On the Colab machine: every test in a PRoot of its own. suite.py N [TEST...] (no names: all), N at a time"""
import re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
n, names, file = int(sys.argv[1]), sys.argv[2:], '/root/kit/tests/test_andchat.py'
if not names:
    group = None
    for l in open('/content/alp' + file).read().split('\n'):
        if m := re.match(r'class (\w+)', l): group = m[1]
        if m := re.match(r'    def (test_\w+)', l): names.append(f'{group}.{m[1]}')
def one(name):
    start = time.time()
    try: r = subprocess.run(['/content/in.sh', 'python3', '-I', file, name], capture_output=True, text=True, timeout=240); return name, r.returncode, r.stderr, time.time() - start
    except subprocess.TimeoutExpired as e: return name, 99, 'TIME OUT ' + str(e.stderr)[-1500:], time.time() - start
bad = 0
with ThreadPoolExecutor(n) as pool:
    for name, code, err, secs in pool.map(one, names):
        print('ok  ' if code == 0 else 'FAIL', name, f'{secs:.0f}s', flush=True)
        if code: bad += 1; print(err[-3000:], flush=True)
print(f'{len(names) - bad} of {len(names)} tests passed', flush=True)
