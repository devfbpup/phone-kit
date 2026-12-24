# Phone kit

Opens an AndCode Claude chat full screen in Termux or a browser, on the same phone.

## Set up a new phone
Needs [AndCode](https://github.com/yuga-hashimoto/and-code) with Claude signed in and at least one chat started, and
[Termux](https://f-droid.org/packages/com.termux/) from F-Droid.

1. **AndCode > Tools > Terminal:**
   ```
   apk add git github-cli
   gh auth login
   gh repo clone phone-kit /workspace/phone-kit
   sh /workspace/phone-kit/andcode/setup.sh
   ```
2. **Termux:** paste the `curl ...` line that step 1 prints.
3. **AndCode terminal:** paste the `andchat addkey ...` line that step 2 prints.
4. **Termux:** type `andchat`. Claude asks once whether to trust `/workspace`.

## Use
| Command | Where | What |
|---|---|---|
| `andchat` | Termux | menu of all Claude, Codex and OpenCode chats, newest first; new ones appear by themselves |
| `andchat new` | Termux | start a new Claude chat |
| `andchat newest` / `andchat ID` / `andchat list` | Termux | open the newest or a certain chat, or only list them |
| `andchat web` | Termux | address for a browser on this phone; keep it private |
| `andchat-server restart` | AndCode terminal | restart the connection |
| `andchat addkey '...'` | AndCode terminal | let another SSH app in: host 127.0.0.1, port 8024, user root |

- **Keyboard:** use the keyboard button in Termux's bottom row. Tapping the chat does not open it in full screen.
- **Switch chats:** Ctrl+b then d leaves a chat running; run `andchat` again to pick another.
- **One place at a time:** AndCode's own chat screen is a separate Claude process, so do not type in both.
- **"AndCode is not answering":** open AndCode's terminal and run `andchat-server`.

## Other parts
- `colab-kit/`: Google Colab from the command line, see its README.
- `termux/extras/`: `mychat` and `claude-update-wifi`, only for a Termux that has Claude Code itself installed.

## Not in here, on purpose
Chats, notes, logins, SSH keys and the browser address. Each phone makes its own keys and address.

The font is [JuliaMono](https://github.com/cormullion/juliamono), under the licence in `termux/JuliaMono-LICENSE`.
