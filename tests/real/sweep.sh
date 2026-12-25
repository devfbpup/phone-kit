#!/bin/bash
# Ends what is left when a test was cut off, and the stand-in for Claude's API. It only touches programs that have the home folder of a test.
RIG=/tmp/andchat-rig
for e in /proc/[0-9]*/environ; do p=${e#/proc/}; p=${p%/environ}
  tr '\0' '\n' 2>/dev/null <"$e" | grep -q "^HOME=\(/tmp/andchat-test-\|$RIG/\)\|^CODEX_HOME=.*/andchat-codex-test$" && { echo "$p $(tr '\0' ' ' 2>/dev/null <"/proc/$p/cmdline" | cut -c1-70)"; kill -9 "$p" 2>/dev/null; }; done
pkill -f "fake_api.py .*$RIG/api.log"
for d in /tmp/andchat-test-*; do [ -d "$d" ] && { tmux -S "$d/outer" kill-server 2>/dev/null; rm -rf "$d"; }; done; rm -rf "$RIG" ~/.cache/andchat-codex-test
