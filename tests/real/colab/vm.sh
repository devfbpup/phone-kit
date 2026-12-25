#!/bin/bash
# vm.sh 'COMMAND' [FILE...]: puts these files into /content on a Colab machine and runs the command there. In one go, because every connection takes a while.
#   VM      the name of the machine (andchat-tests). First: colab new -s andchat-tests    At the end: colab stop -s andchat-tests
#   COLAB   the command of Google's Colab CLI (colab)      T   how many seconds the command may take (60)
VM=${VM:-andchat-tests} COLAB=${COLAB:-colab} T=${T:-60}; f=$(mktemp -d); trap 'rm -r "$f"' EXIT; run=run-$$.sh; mkdir "$f/x"
echo 'cd /content' >"$f/$run"
[ $# -lt 2 ] || { cp "${@:2}" "$f/x/"; { echo 'base64 -d <<X | tar xz --no-same-owner'; tar cz -C "$f/x" . | base64; echo X; } >>"$f/$run"; }
echo "$1" >>"$f/$run"
for n in 1 2 3; do timeout 40 $COLAB upload -s "$VM" "$f/$run" "/content/$run" </dev/null >/dev/null 2>&1 && break; sleep 2; done
said=$(timeout $((T + 20)) $COLAB ssh --force -s "$VM" -- "timeout $T bash /content/$run >/content/$run.txt 2>&1 </dev/null; echo code \$?; cat /content/$run.txt" </dev/null 2>&1 | grep -v '^\[colab\]')
echo "$said"; grep -q '^code [0-9]' <<<"$said" || { echo "No answer from the machine $VM. Does it run ($COLAB sessions)? Else try again: the connection can be bad for a moment."; exit 1; }
