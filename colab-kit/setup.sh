#!/bin/sh
# Installs Google's Colab CLI plus the commands colab, colab2 and colab-login.
# Works for any coding agent or plain shell. Safe to run again (repairs or updates; keeps logins).
#   sh setup.sh            newest version
#   COLAB_VERSION=0.8.1 sh setup.sh     a fixed version (0.8.1 is the one tested)
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
APP="${COLAB_APP_DIR:-$HOME/.local/share/colab-cli}"
ACC="${COLAB_ACCOUNTS_DIR:-$HOME/.local/share/colab-accounts}"
if [ -n "${COLAB_BIN_DIR:-}" ]; then BIN=$COLAB_BIN_DIR
elif [ -w /usr/local/bin ]; then BIN=/usr/local/bin
else BIN=$HOME/.local/bin; fi
PKG="google-colab-cli${COLAB_VERSION:+==$COLAB_VERSION}"
# Termux: its own Python has no ready-made parts for this, so use its Linux (glibc) Python: pkg install python-glibc libsqlite-glibc
PY=python3; NOPRE=
case "${PREFIX:-}" in *com.termux*)
  PY=$PREFIX/glibc/bin/python3; NOPRE="unset LD_PRELOAD"; unset LD_PRELOAD
  "$PY" -c "import sqlite3" 2>/dev/null || { echo "Run first: pkg install python-glibc libsqlite-glibc" >&2; exit 1; } ;;
esac
mkdir -p "$BIN" "$ACC/1" "$ACC/2"; chmod 700 "$ACC" "$ACC/1" "$ACC/2"

# 1. The CLI, in its own Python environment. keyrings.alt stores logins where there is no OS keyring.
if [ ! -x "$APP/bin/python" ]; then
  "$PY" -m venv "$APP" 2>/dev/null || { rm -rf "$APP"; uv venv --seed "$APP"; }
fi
"$APP/bin/python" -m pip install -q --no-cache-dir --disable-pip-version-check --upgrade "$PKG" keyrings.alt

# 2. An SSH key only for Colab machines (made once, never copied off this device by this script).
if command -v ssh-keygen >/dev/null 2>&1; then
  mkdir -p "$ACC/ssh"; chmod 700 "$ACC/ssh"
  [ -f "$ACC/ssh/id_ed25519" ] || ssh-keygen -q -t ed25519 -N '' -C colab -f "$ACC/ssh/id_ed25519"
  for n in 1 2; do [ -e "$ACC/$n/.ssh" ] || ln -s "$ACC/ssh" "$ACC/$n/.ssh"; done
else echo "note: ssh-keygen is missing, so 'colab ssh' will not work until OpenSSH is installed" >&2; fi

# 3. One command per Google account. Fixed folders, so every agent shares the same logins.
for n in 1 2; do
  name=colab; [ $n = 1 ] || name=colab$n
  cat > "$BIN/$name" <<W
#!/bin/sh
# Google Colab CLI, account $n (made by colab-kit/setup.sh)
$NOPRE
export HOME="$ACC/$n"
export XDG_DATA_HOME="\$HOME/.local/share" XDG_CONFIG_HOME="\$HOME/.config"
export PYTHON_KEYRING_BACKEND=keyrings.alt.file.PlaintextKeyring
umask 077
# ssh looks for keys in the system home, not \$HOME, so name the key (a later -i still wins)
if [ "\${1:-}" = ssh ] && [ -f "$ACC/ssh/id_ed25519" ]; then shift; set -- ssh -i "$ACC/ssh/id_ed25519" "\$@"; fi
exec "$APP/bin/colab" "\$@"
W
  chmod 755 "$BIN/$name"
done
sed "s|@ACC@|$ACC|; s|@BIN@|$BIN|" "$HERE/colab-login.sh" > "$BIN/colab-login"; chmod 755 "$BIN/colab-login"
"$BIN/colab" version
echo "Installed in $BIN. Next: colab-login 1   (and colab-login 2)"
