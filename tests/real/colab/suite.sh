#!/bin/bash
# All tests on a Colab machine (see vm.sh), because they make a phone too hot: suite.sh [N] [TEST...] starts them, N at a time (4). suite.sh show: how far are they?
cd "$(dirname "$0")" || exit
[ "$1" != show ] || exec ./vm.sh 'echo "$(grep -c "^ok" tests.txt) ok"; grep -v "^ok" tests.txt | tail -c 7000; pgrep -f "^python3 /content/suite.py" >/dev/null && echo "still running"; true'
[ $# -gt 0 ] || set -- 4
f=$(mktemp -d); (cd ../../.. && tar czf "$f/kit.tgz" $(git ls-files -co --exclude-standard))
T=170 ./vm.sh "bash setup.sh; pkill -f '^python3 /content/suite.py'; pkill -f '^/content/dl/proot.*tests/test_andchat'; sleep 1
rm -rf alp/root/kit alp/tmp/andchat-test-*; mkdir -p alp/root/kit; tar xzf kit.tgz -C alp/root/kit --no-same-owner
nohup setsid python3 /content/suite.py $* >/content/tests.txt 2>&1 </dev/null & sleep 20; cat /content/tests.txt" "$f/kit.tgz" setup.sh suite.py; rm -r "$f"
