# AndCode's Terminal button: show the chat used last, live and view only, before the command line.
# Ctrl+C goes to the command line. Turn off: touch ~/.config/andchat/no-auto     Back on: rm that file.
# Only AndCode's own terminal sets this mix of variables; SSH, tmux and Claude's own shells are left alone.
if [ -n "${BASH_VERSION:-}" ] && [ "${CLAUDE_CODE_DISABLE_ALTERNATE_SCREEN:-}" = 1 ] && [ "${COLORTERM:-}" = truecolor ] \
   && [ -z "${SSH_CONNECTION:-}${TMUX:-}${CLAUDECODE:-}" ] && [ -t 0 ] && [ -x /usr/local/bin/andchat ]; then
  CLAUDE_PID=$$ /usr/local/bin/andchat-server quiet  # so opening AndCode's Terminal is enough to connect
  if [ ! -e ~/.config/andchat/no-auto ]; then
    _andchat_first() {
      PROMPT_COMMAND=$_andchat_old; unset -f _andchat_first; unset _andchat_old
      local line
      echo "Opening your chat..."
      # AndCode may type a command (a project action) into a new terminal: run that instead.
      if IFS= read -r -t 1 line; then [ -z "$line" ] || { history -s -- "$line"; eval "$line"; }; return; fi
      /usr/local/bin/andchat live --all
      printf '\nCommand line. Type  andchat  to write in a chat here, or  andchat live  to watch again.\n'
    }
    _andchat_old=${PROMPT_COMMAND:-}
    PROMPT_COMMAND=_andchat_first
  fi
fi
