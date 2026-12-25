# Tests with the real agents

`../test_andchat.py` uses stand-ins for the agents, so it is quick and needs nothing. The scripts here use the real Claude Code,
Codex and agy (Antigravity). Only the *servers* behind them are stand-ins, so they need no account and cost nothing.
They print what is on the screen, for you to look at.

They leave your chats alone: every script has a home folder of its own in `/tmp/andchat-rig`. `sweep.sh` removes that, and ends
what a cut-off test left running. A phone gets hot quickly, so do not run more than two at a time.

## Claude Code
On the phone, in AndCode's terminal: `ACCEPTED=1 bash tests/real/claude/main.sh`

| | |
|---|---|
| `main.sh` | AndCode and the terminal, the terminal alone, AndCode again: who answers, and how many processes are left |
| `slow.sh 9` | the terminal gets an answer while AndCode's Claude is still starting |
| `taps.sh` | all buttons by tapping, and the question of the first time. `CHAT=ID` does it in a copy of one of your chats |
| `slash.sh`, `slash2.sh`, `slash3.sh` | the list of commands: by typing, by tapping, and how long it takes. `/clear` with and without AndCode |
| `cmds.sh /model /context` | what commands do in a process like AndCode's |
| `first.sh /status` | Claude Code's own screen with a command as its first message |
| `hidden.sh`, `own.sh` | the list of Claude Code's own screen: how andchat reads it, and what a tap does there |
| `blink.sh` | what the terminal app gets every second while Claude works |

- `fake_api.py` is there instead of Claude. Your message decides what it does: `say WORDS`, `slow SECONDS`, `tool SECONDS`, `ask`.
- `ACCEPTED=1` means that the question about "Bypass Permissions mode" is answered already.
- `env.sh` and `app.sh` are the parts that the others share: the home folder, and AndCode next to a terminal.

## Codex
- `codex/codex.sh =/ ~1 '?'`: a Codex that nobody sees. `=TEXT` types something, `~1` waits a second, `?` shows the screen, `end` closes it.
- `codex/taps.sh`: taps and swipes in its list of commands, in a tab of andchat.

## Looks
- `looks/list.py`: the list of commands with what the Claude Code on this phone tells. `looks/pics.py FOLDER` makes pictures of it,
  and `looks/draw.py` makes one of any tmux screen.
- `looks/eye.sh ID`: opens one of your own chats on a screen that nobody sees. It sends nothing.

## Also on the phone
- `two.sh TEST...`: some of the normal tests, two at a time. It shows only what fails.
- `agy/bench.py`: how long a look at 150 chats of agy takes. It uses the stand-in for agy.

## On a Colab machine
For what is too much for a phone. It needs Google's Colab CLI (see `colab-kit/`), and a machine:
`colab new -s andchat-tests`. At the end: `colab stop -s andchat-tests`.

- `colab/suite.sh` starts all tests of `../test_andchat.py` there, `colab/suite.sh show` tells how far they are.
- `agy/run.sh real`: the whole way with the real agy, set up as on a phone. `agy/run.sh` lists the others.
- `VM=NAME` uses another machine, `COLAB=colab2` the second account of `colab-kit/`.
