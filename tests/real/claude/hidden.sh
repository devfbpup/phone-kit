# How andchat reads the list of Claude Code's own screen, with times: it starts that screen out of sight, types "/", and reads what it shows.
. "$(dirname "$0")/env.sh" hidden; mkdir -p "$T/s"
python3 -I - "$T" "$CLEAN" "$CLAUDE" <<'P'
import re, shlex, subprocess, sys, time
T, clean, claude = sys.argv[1], shlex.split(sys.argv[2]), sys.argv[3]
def tx(*a): return subprocess.run(['tmux', '-S', T + '/s/t', '-f', '/dev/null', *a], capture_output=True, text=True)
row = re.compile(r'^\s*❯?\s*/([\w:.-]+)(?: \(([^)]*)\))?\s{2,}(\S.*?)\s*$', re.M)
start = time.time(); sent, found, n = 0, [], 0
tx('new-session', '-d', '-x', '400', '-y', '400', '-c', T + '/work', *clean, 'CLAUDE_CODE_DISABLE_ALTERNATE_SCREEN=1', 'CLAUDE_CODE_SKIP_PROMPT_HISTORY=1', claude, '--session-id', '00000000-0000-4000-8000-000000000000',
   '--settings', '{"disableAllHooks": true, "remoteControlAtStartup": false}', '--strict-mcp-config', '--mcp-config', '{"mcpServers": {}}')
while time.time() - start < 25:
    time.sleep(.15); screen = tx('capture-pane', '-p').stdout
    if not sent:
        if re.search('^❯', screen, re.M): sent = time.time() - start; tx('send-keys', '-l', '/')
        continue
    found = row.findall(screen)
    if found and len(found) == n: break
    n = len(found)
tx('kill-server'); print(f'ready after {sent:.1f} s, {len(found)} commands after {time.time() - start:.1f} s'); print(' '.join(x[0] for x in found) or screen[:1500])
P
