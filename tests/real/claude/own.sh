# Claude Code's own list of commands: a tap on its third line, and how many commands the arrow keys can reach.
. "$(dirname "$0")/env.sh" own; tx() { $CLEAN tmux -S "$T/tx" -f /dev/null "$@"; }
show() { echo "---- $1"; tx capture-pane -p -t r | grep -v '^ *$' | cut -c1-58 | tail -${2:-10}; }
start() { tx new-session -d -s r -x $1 -y $2 -c "$T/work" $CLEAN CLAUDE_CODE_NO_FLICKER=1 sh -c "$CLAUDE --settings '{\"disableAllHooks\": true}' --strict-mcp-config --mcp-config '{\"mcpServers\": {}}'; echo ENDED \$?; sleep 9"; tx set -g mouse on
  for i in $(seq 150); do tx capture-pane -p -t r | grep -q '^❯' && break; sleep .1; done; sleep 1; tx send-keys -t r -l /; sleep 1.5; }
start 56 26; show "after /" 12; r=$(tx capture-pane -p -t r | grep -n -E '^ *❯? */[a-z]' | sed -n 3p | cut -d: -f1)
tx send-keys -t r -l "$(printf '\033[<0;8;%dM' $r)"; sleep .1; tx send-keys -t r -l "$(printf '\033[<0;8;%dm' $r)"; sleep 1.2; show "after a tap on line $r" 12; tx kill-server
start 240 40; $CLEAN python3 -I - "$T/tx" <<'P'
import re, subprocess, sys, time
def tx(*a): return subprocess.run(['tmux', '-S', sys.argv[1], '-f', '/dev/null', *a], capture_output=True, text=True).stdout
row, seen, still, start = re.compile(r'^\s*❯?\s*/([\w:.-]+)(?: \([^)]*\))?\s{2,}\S', re.M), [], 0, time.time()
while still < 3 and time.time() - start < 30:
    before = len(seen); seen += [x for x in row.findall(tx('capture-pane', '-p', '-t', 'r')) if x not in seen]
    still = still + 1 if len(seen) == before else 0; tx('send-keys', '-t', 'r', *['Down'] * 4); time.sleep(.12)
print(f'---- with the arrow keys: {len(seen)} commands in {time.time() - start:.0f} s'); print(' '.join(seen))
P
tx kill-server
