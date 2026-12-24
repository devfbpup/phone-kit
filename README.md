# Phone kit

All your AndCode chats (Claude, Codex, OpenCode) live and full screen in Termux, or in any other SSH app on the same phone.

## Set up a phone
You need [AndCode](https://github.com/yuga-hashimoto/and-code) with an agent signed in, and
[Termux](https://f-droid.org/packages/com.termux/) from F-Droid.

1. **AndCode > Tools > Terminal:**
   ```
   apk add github-cli
   gh auth login
   gh repo clone devfbpup/phone-kit /workspace/phone-kit
   sh /workspace/phone-kit/andcode/setup.sh
   ```
   `gh auth login` shows a code. Open github.com/login/device in your browser and type it there. It is needed once per
   phone, because this repository is private.
2. **Termux:** paste the line that step 1 shows at the end.
3. **Termux:** type `andchat`

That is all. New chats appear in the list by themselves, and after a restart of AndCode the connection comes back by itself.

The first time, Claude Code asks for a color style and whether you trust the folder. Choose **Yes, I trust this folder**;
the other answer closes Claude.

## Use
| Command | What it does |
|---|---|
| `andchat` | all chats: tap one to open it, or type to search everything said in them |
| `andchat new` | start a new Claude chat; `andchat new FOLDER` starts it in that folder |
| `andchat newest` | open the chat used last |
| `andchat live` | watch the chat that is being used now, view only |
| `andchat update` | get the newest version |
| `andchat help` | everything else |

- **Back to the list:** tap **‹ Chats** at the top, or press Ctrl+Q. The chat keeps running.
- **Keyboard:** use the keyboard button in Termux's bottom row. Tapping the chat does not open it.
- **A chat that is also open in AndCode:** choose **Continue here**. That closes it there and nothing is lost. While it is
  working, andchat does not close it and lets you watch it live.
- **AndCode's own chat screen** does not show what you write in Termux in a chat that it already has, but the agent
  remembers it. Claude chats that you started in Termux can be added to AndCode: turn on *Settings > Agents > Claude Code >
  Import terminal sessions*, then use *Import from terminal* in the side menu.
- **AndCode's Terminal button** shows the chat used last, live. Ctrl+C goes to the command line.

## Other apps
- **Another SSH app, like Moshi:** host `127.0.0.1`, port `8024`, user `root`, with a key. Copy the app's *public* key and
  type `andchat addkey 'ssh-ed25519 AAAA...'` in AndCode's terminal. After connecting, type `andchat`.
- **A browser on this phone:** `andchat web` shows the address. Keep it private: it opens your chats without a password.

## When it does not connect
Press Enter in Termux to open AndCode; Termux goes on by itself as soon as AndCode answers. If it does not:

- **AndCode with OpenCode** (the normal installation) opens the connection when it starts.
- **AndCode with only Claude Code** opens it when you send a message in a Claude chat or open Tools > Terminal. Pressing
  Stop in that chat also cuts the connection, until the next message.
- To open it by hand, type `andchat-server` in AndCode's terminal. It also says what is wrong.

Only apps on this phone can reach the connection, and only with a key or the secret browser address.

## Settings
Type these in AndCode's terminal:

| | |
|---|---|
| `touch ~/.config/andchat/no-bar` | no bar at the top of a chat |
| `touch ~/.config/andchat/no-auto` | the Terminal button goes straight to the command line |
| `echo 'SSH=9024 WEB=9681' > ~/.config/andchat/ports` | other ports; run `setup.sh` again and connect Termux again |

## Other parts
- `colab-kit/`: Google Colab from the command line, see its README.
- `termux/extras/`: `mychat` and `claude-update-wifi`, only for a Termux that has Claude Code itself installed.
- `tests/`: `python3 tests/test_andchat.py` in AndCode checks andchat with made-up chats. It does not touch yours.

## Not in here, on purpose
Chats, notes, logins, SSH keys and the browser address. Each phone makes its own keys and address.

The font is [JuliaMono](https://github.com/cormullion/juliamono), under the licence in `termux/JuliaMono-LICENSE`.
