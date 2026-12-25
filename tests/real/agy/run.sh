#!/bin/bash
# Tests with the real agy on a Colab machine (see ../colab/vm.sh). gem.py is there instead of Google, so agy needs no account. The first time takes longer.
#   run.sh real     the whole way as on a phone: agy in Debian 12 in one PRoot (host.py is AndCode there), andchat with tmux in Alpine in another one (real.py).
#                   They have only /workspace in common. It shows what is on the screen, and OK or FAIL for every step
#   run.sh refuse   what agy does with messages that come while it stops, or while it waits for an answer
#   run.sh fresh    setup.sh like on a new phone, without and with AndCode's answer
cd "$(dirname "$0")" && f=$(mktemp -d) || exit; trap 'rm -r "$f"' EXIT; (cd ../../.. && tar czf "$f/kit.tgz" $(git ls-files -co --exclude-standard))
API='pkill -f "gem.py 9911"; nohup setsid python3 gem.py 9911 gem.log >/dev/null 2>&1 </dev/null & sleep 1'
KIT='rm -rf alp/root/kit; mkdir -p alp/root/kit alp/workspace; tar xzf kit.tgz -C alp/root/kit --no-same-owner'
case $1 in
  real) T=${T:-100} ../colab/vm.sh "bash setup.sh agy; pkill -f host.py; pkill -f 'agy acp'; pkill -f agy-door; $KIT; cp real.py alp/root/; $API
sed 's|-b /dev |-b /content/ws:/workspace -b /dev |' in.sh >in-ws.sh; chmod +x in-ws.sh; nohup setsid python3 host.py >host.log 2>&1 </dev/null & sleep 1
timeout 90 ./in-ws.sh python3 -I /root/real.py; tail -5 host.log" "$f/kit.tgz" ../colab/setup.sh ../../../andcode/agy-door gem.py host.py real.py;;
  refuse) T=${T:-100} ../colab/vm.sh "bash setup.sh agy; $API; timeout 60 python3 refuse.py" ../colab/setup.sh gem.py acp.py refuse.py;;
  fresh) T=${T:-100} ../colab/vm.sh "bash setup.sh; $KIT; rm -rf new; mkdir new; sed 's|-b /dev |-b /content/new:/workspace -b /dev |' in.sh >in-new.sh; chmod +x in-new.sh; cp fresh.sh alp/root/; timeout 90 ./in-new.sh sh /root/fresh.sh" "$f/kit.tgz" ../colab/setup.sh fresh.sh;;
  *) sed -n '2,7s/^# *//p' "$0";;
esac
