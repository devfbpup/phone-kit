# See run.sh. A new phone: its own home folder, and other ports than those of the tests.
export HOME=/root/newphone; rm -rf $HOME; mkdir -p $HOME/.config/andchat; echo 'SSH=8924 WEB=8925' >$HOME/.config/andchat/ports; K=/root/kit/andcode
sh $K/setup.sh update; echo "exit $?"; ls -la /workspace/.andchat | cut -c1-90; cmp $K/agy-door /workspace/.andchat/agy-door && echo "agy-door is in place"
printf '#!/usr/bin/env python3\nimport json, sys\nfor l in sys.stdin: print(json.dumps({"jsonrpc": "2.0", "id": 1, "result": {"content": [{"type": "text", "text": json.loads(l)["params"]["name"]}]}}))\n' >/usr/local/bin/andcode-settings-mcp.py
chmod 755 /usr/local/bin/andcode-settings-mcp.py; sh $K/setup.sh update; echo "exit $?"; andchat list; rm /usr/local/bin/andcode-settings-mcp.py; pkill -f 'dropbear.*8924'; pkill -f 'ttyd.*8925'
