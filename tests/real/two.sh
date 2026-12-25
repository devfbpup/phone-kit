#!/bin/bash
# Tests of ../test_andchat.py on the phone: two.sh Agy.test_commands ... Two at a time, because more of them make it too hot. It shows only what fails.
cd "$(dirname "$0")/.." && export L=$(mktemp -d) && printf '%s\n' "$@" | xargs -P 2 -I{} sh -c 'timeout 110 python3 -I test_andchat.py {} >$L/{} 2>&1 && echo "ok   {} $(grep -o "in [0-9.]*s" $L/{})" || { echo "FAIL {}"; tail -n 45 $L/{}; }'; rm -r "$L"
