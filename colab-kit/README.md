# Colab from the command line (for any coding agent)

Plain shell commands. They do not depend on Claude, AndCode or any other agent.

| Command | What it does |
|---|---|
| `colab ...` | Google's Colab CLI on Google account 1 |
| `colab2 ...` | the same on Google account 2; **use this one for new machines** |
| `colab-login status` | shows which accounts are signed in |
| `colab-login 1` / `colab-login 2` | starts a sign-in and prints a Google link |
| `colab-login 2 CODE` | finishes it with the code Google shows (`-` reads the code from stdin) |

## Everyday use
```
colab2 new -s job [--gpu T4|L4|A100|H100] [--high-mem]
colab2 exec -s job -f script.py          # or: echo 'print(1)' | colab2 exec -s job
colab2 ssh -s job -- 'nvidia-smi'
colab2 upload -s job local.zip /content/local.zip
colab2 download -s job /content/out.csv out.csv
colab2 sessions ; colab2 usage
colab2 stop -s job                       # always stop machines you started
```

## Rules
- Machines spend the user's compute units. Stop the ones you started when done.
- Never stop a machine you did not start without asking the user.
- Run commands with `</dev/null` so they cannot hang waiting for a prompt.
- Uploads of about 50 MB timed out before; about 6 MB worked. Split large files.
- An SSH "name resolution" error is usually brief: wait 15 seconds and retry.
- Pick a unique machine name. If two agents use the same name, one machine is left running as `[?] m-s-...` in
  `sessions`; stop it with `stop -s m-s-...` once you are sure it is yours.
- Files on a machine are lost when it stops. Download results first.

## Move to another app, phone or computer
Copy this folder there, run `sh setup.sh`, then `colab-login 1` and `colab-login 2`.
Needs Python 3 with venv (or `uv`), and OpenSSH for `colab ssh`. Run it again to update or repair.
Tested with google-colab-cli 0.8.1 (`COLAB_VERSION=0.8.1 sh setup.sh` pins it).

Logins are in `~/.local/share/colab-accounts/` as unencrypted files readable only by this user.
They are not in this folder. Do not copy them into a repository or shared storage.
