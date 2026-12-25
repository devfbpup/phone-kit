# Phone kit

All your AndCode chats (Claude, Codex, OpenCode, Antigravity) full screen in Termux, or in any other SSH app on the same phone.

**Chats with Claude and with agy (Antigravity) are one chat everywhere.** AndCode's chat screen, Termux, a browser: all of them
show the same chat live, and it does not matter where you write. One agent answers, and it knows everything.

## Set up a phone
You need [AndCode](https://github.com/yuga-hashimoto/and-code) with an agent signed in, and
[Termux](https://f-droid.org/packages/com.termux/) from F-Droid.

1. **AndCode > Tools > Terminal:**
   ```
   apk add git
   git clone https://github.com/devfbpup/phone-kit /workspace/phone-kit
   sh /workspace/phone-kit/andcode/setup.sh
   ```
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

- **Back to the list:** tap **‹ Chats** at the top, or press CTRL+Q. The chat keeps running.
- **Keyboard:** use the keyboard button in Termux's bottom row. Tapping the chat does not open it.
- **In a chat with Claude or agy:** type at the bottom and press ENTER. CTRL+J starts a new line. It is fine to write while the
  agent is working, and to switch between AndCode and the terminal at any moment.
- **Buttons:** tap the colored buttons at the bottom, or press the keys next to them. `CTRL+F` means: tap CTRL in Termux's
  bottom row, then F.
  - **Stop** stops the agent. It takes two taps, so a slip of the finger does nothing.
  - **Claude Code** opens Claude Code's own screen, with all of its menus. While Claude is working, it opens as soon as Claude
    is done. AndCode keeps showing what happens. **✕ Claude Code** at the top closes it, and so does `/exit`.
  - When the agent asks you something, tap an answer.
- **Commands:** type `/` to see all commands of the agent in this chat. The list comes from Claude, Codex, OpenCode or agy itself:
  what they add shows up, and what they remove is gone, without an update here. Type more letters to search, swipe to scroll. Tap
  a command to fill it in, then press ENTER. (In an OpenCode chat a tap runs it at once.)
  - In a Claude chat a second tap runs it too, and `/model`, `/effort` and some others show what you can choose. Commands that
    need Claude Code's own screen, like `/resume` or `/permissions`, open it.
  - `/clear` starts a new chat right here, and in AndCode too while `⇄ AndCode` shows above the line where you type. The old
    chat stays in the list.
  - The first `/` in a chat with Claude or agy takes some seconds. After that the list is there at once, and looks for news in
    the background: once a day, and after an update or when you added a command or skill.
- **"Bypass Permissions mode":** Claude Code asks about this once in its own screen, if AndCode lets Claude work without asking
  you. "Yes, I accept" (press ↓, then ENTER) opens the screen, "No, exit" goes back.
- **New chats** that you start in the terminal begin with Claude Code's own screen.
- **AndCode's Terminal button** shows the chat used last, live, line by line. Type a message there and press Enter; Ctrl+C goes
  to the command line. `/` and Enter prints the commands. A Codex or OpenCode chat is view only there.

### What to expect in AndCode's chat screen
- What you typed in the terminal has the line **You, in the terminal**, because AndCode has no way to show it as yours.
- After you press Stop there, or restart AndCode, that screen gets nothing from the terminal until you write in it. Then it
  first shows what it missed.
- After you stop Claude in the terminal, that screen says `error_during_execution` until you write in it. Nothing is broken.
- A question that you answered in the terminal can stay on that screen. It is answered; ignore it.
- A Claude chat that you started in the terminal is not in AndCode's list by itself. Turn on *Settings > Agents > Claude Code >
  Import terminal sessions*, then use *Import from terminal* in the side menu.

### Chats with agy (Antigravity)
- They show up after you signed in to agy in AndCode and sent it a message there. New chats with agy start in AndCode too.
- agy starts with your first message in AndCode. Until then you can read its chats in the terminal, but not write in them.
- When agy asks you something and you answer in the terminal, it gets your answer as a message.
- The answer to some commands, like `/usage`, shows only on AndCode's chat screen.
- agy starts a small program for this: `andchat` in its list of MCP servers. It gives agy no tools. It only copies what is said
  to `/workspace/.andchat` and passes on what you type. If you do not want agy's chats in the terminal, remove it from that list.

Codex and OpenCode chats are not shared like this: the terminal opens them on its own, and AndCode's screen does not show what
you write there.

## Other apps
- **Another app with its own Linux terminal, like Horus:** it works like Termux. Run `sh /workspace/phone-kit/andcode/setup.sh`
  again, paste the line in that terminal instead, then type `andchat` there. It opens your AndCode chats; the chats of that
  app itself stay in that app.
- **An SSH app, like Moshi:** host `127.0.0.1`, port `8024`, user `root`, with a key. Copy the app's *public* key and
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
  `tests/real/` does it with the real agents, see its README.

## Not in here, on purpose
Chats, notes, logins, SSH keys and the browser address. Each phone makes its own keys and address.

The font is [JuliaMono](https://github.com/cormullion/juliamono), under the licence in `termux/JuliaMono-LICENSE`.
