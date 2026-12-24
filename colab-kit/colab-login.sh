#!/bin/sh
# Sign in to Colab without a terminal prompt (made by colab-kit/setup.sh).
#   colab-login 1          start sign-in for account 1 and print the Google link
#   colab-login 1 CODE     finish with the code Google shows ("-" reads it from stdin)
#   colab-login status     show whether each account works
ACC="@ACC@"; BIN="@BIN@"
cmd() { [ "$1" = 1 ] && echo "$BIN/colab" || echo "$BIN/colab$1"; }
check() { timeout 60 "$(cmd "$1")" usage </dev/null >"$ACC/$1/check.log" 2>&1; r=$?; [ $r = 0 ] && ! grep -q 'accounts.google.com' "$ACC/$1/check.log"; }
umask 077
case "${1:-}" in
  status) for n in 1 2; do { if check $n; then echo "account $n: signed in"; else echo "account $n: not signed in"; fi; } & done; wait; exit ;;
  1|2) n=$1 ;;
  *) sed -n '2,5p' "$0"; exit 2 ;;
esac
D="$ACC/$n"; F="$D/login.fifo"; L="$D/login.log"; P="$D/login.pid"
if [ $# -lt 2 ]; then
  if check $n; then echo "account $n is already signed in"; exit 0; fi
  [ -f "$P" ] && kill "$(cat "$P")" 2>/dev/null
  rm -f "$F" "$L" "$P"; mkfifo "$F"
  BROWSER=echo PYTHONUNBUFFERED=1 nohup timeout 1800 "$(cmd $n)" sessions 0<>"$F" >"$L" 2>&1 &
  echo $! > "$P"
  i=0; while [ $i -lt 40 ]; do
    U=$(grep -o 'https://accounts\.google\.com[^ ]*' "$L" 2>/dev/null | head -1)
    [ -n "$U" ] && { echo "$U"; exit 0; }
    sleep 1; i=$((i+1)); done
  echo "No sign-in link appeared:" >&2; tail -5 "$L" >&2; exit 1
fi
C=$2; [ "$C" = - ] && IFS= read -r C
{ [ -p "$F" ] && kill -0 "$(cat "$P" 2>/dev/null)" 2>/dev/null; } || { echo "No sign-in is waiting; run: colab-login $n" >&2; exit 1; }
printf '%s\n' "$C" > "$F"
i=0; while [ $i -lt 45 ] && kill -0 "$(cat "$P")" 2>/dev/null; do sleep 1; i=$((i+1)); done
if check $n; then rm -f "$F" "$L" "$P"; echo "account $n: signed in"
else echo "Sign-in failed:" >&2; tail -4 "$L" >&2; exit 1; fi
