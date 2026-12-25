# The real Codex in a terminal that nobody sees, with a home of its own and without an account: codex.sh KEY...
#   =TEXT types text, ~N waits, "?" shows the screen, "end" closes it, other words are keys. Each call goes on in the same Codex.
D=$(cd "$(dirname "$0")" && pwd); KIT=$(cd "${KIT:-$D/../../../andcode}" && pwd); RIG=/tmp/andchat-rig; CX=$RIG/cx
export CODEX_HOME=$HOME/.cache/andchat-codex-test; mkdir -p "$CODEX_HOME" "$CX/work"  # Codex does not want its home in /tmp
cat >"$CODEX_HOME/config.toml" <<T
model = "gpt-5"
model_provider = "fake"
[model_providers.fake]
name = "fake"
base_url = "http://127.0.0.1:9/v1"
env_key = "FAKE_KEY"
wire_api = "responses"
[projects."$CX/work"]
trust_level = "trusted"
T
# It cannot go online: with a new home it would load more than 100 MB of plugins.
OFF="FAKE_KEY=x HTTPS_PROXY=http://127.0.0.1:9 https_proxy=http://127.0.0.1:9 GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.proxy GIT_CONFIG_VALUE_0=http://127.0.0.1:9 CODEX_HOME=$CODEX_HOME"
[ "${0##*/}" = codex.sh ] || return 0
tx() { env -u TMUX -u TMUX_PANE tmux -S "$CX/t" -f /dev/null "$@"; }
[ "$1" != end ] || { tx kill-server; rm -rf "$CODEX_HOME"; exit; }
if ! tx has-session 2>/dev/null; then
  tx -u new-session -d -x ${W:-56} -y ${H:-26} -c "$CX/work" env -i PATH=$PATH HOME=$HOME TERM=xterm-256color LANG=C.UTF-8 $OFF codex --no-daemon
  for i in $(seq 40); do sleep .4; tx capture-pane -p | grep -q '^›' && break; done
fi
for k in "$@"; do case $k in
  '?') sleep .5; tx capture-pane -p | sed 's/ *$//' | cat -n | grep -v '^ *[0-9]*\s*$';;
  =*) tx send-keys -l "${k:1}"; sleep .3;;
  "~"*) sleep "${k:1}";;
  *) tx send-keys "$k"; sleep .2;; esac; done
