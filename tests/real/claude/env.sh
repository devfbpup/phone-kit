# A home folder for a test, with the real Claude Code and a stand-in for its API: . env.sh NAME
#   ACCEPTED=1   the question about "Bypass Permissions mode" is answered already
#   KIT, PORT    the kit to test (this one), and the port of the stand-in
D=$(cd "$(dirname "$0")" && pwd); KIT=$(cd "${KIT:-$D/../../../andcode}" && pwd); RIG=/tmp/andchat-rig; PORT=${PORT:-28431}; CLAUDE=$(command -v claude)
OWN=$HOME N=$1; T=$RIG/$N; rm -rf "$T"; mkdir -p "$T/home/.claude" "$T/work"; export HOME=$T/home
KEY=sk-ant-test-0123456789abcdefghijklmnop  # made up
pgrep -f "fake_api.py $PORT " >/dev/null || { python3 -I "$D/fake_api.py" "$PORT" "$RIG/api.log" >/dev/null 2>&1 </dev/null & sleep 1.5; }  # ../sweep.sh ends it
python3 -I - "$HOME" "$T/work" "$KEY" "$ACCEPTED" <<'P'
import json, sys
home, work, key, accepted = sys.argv[1:]
json.dump({'hasCompletedOnboarding': True, 'theme': 'dark', 'numStartups': 3, **({'bypassPermissionsModeAccepted': True} if accepted else {}), 'customApiKeyResponses': {'approved': [key[-20:]], 'rejected': []},
           'projects': {x: {'hasTrustDialogAccepted': True, 'hasCompletedProjectOnboarding': True} for x in (work, '/workspace')}}, open(home + '/.claude.json', 'w'))
P
CLEAN="env -i PATH=$PATH HOME=$HOME TERM=xterm-256color LANG=C.UTF-8 IS_SANDBOX=1 USE_BUILTIN_RIPGREP=0 CLAUDE_CODE_DISABLE_AUTOUPDATER=1 CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 DISABLE_TELEMETRY=1 DISABLE_ERROR_REPORTING=1 ANTHROPIC_API_KEY=$KEY ANTHROPIC_BASE_URL=http://127.0.0.1:$PORT"
SDK="$CLAUDE --print --input-format stream-json --output-format stream-json --verbose --include-partial-messages --forward-subagent-text --permission-mode bypassPermissions"  # like AndCode
end_tabs() { tmux -S "$1/tmux-$(id -u)/default" kill-server 2>/dev/null; }  # not with TMUX_TMPDIR: if that folder is gone, tmux takes your own one
ms() { echo $((${EPOCHREALTIME/[.,]/} / 1000)); }  # a clock
line() { python3 -I -c 'import json, sys; print(json.dumps({"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": sys.argv[1]}]}}))' "$1"; }
