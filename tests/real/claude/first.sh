# Does Claude Code's own screen take a command as its first message? first.sh "/status" ...
. "$(dirname "$0")/app.sh" first 40; app new; write 'say hello'; got '"type": *"result"' 1 20; stop_app
for c in "$@"; do
  tx new-session -d -s r -x 56 -y 40 -c "$T/work" $CLEAN sh -c 'claude --resume "$1" "$2"; echo "ENDED $?"; sleep 9' sh "$SID" "$c"
  for i in $(seq 1 60); do tx capture-pane -p -t r | grep -q 'Answer\|hello\|/' && break; sleep .2; done; sleep 3.5; shot "$c"; tx kill-session -t r; sleep .5
done
clean_up
