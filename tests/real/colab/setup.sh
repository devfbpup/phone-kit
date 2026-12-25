# On the Colab machine: an Alpine Linux like the one of AndCode, in a PRoot. "setup.sh agy" also gets the real agy, and Debian 12, in which it runs on a phone.
mkdir -p /content/dl /content/alp /content/deb12; cd /content/dl
if [ ! -e /content/alp/.ready ]; then
  u=https://dl-cdn.alpinelinux.org/alpine/v3.24/releases/x86_64 f=alpine-minirootfs-3.24.1-x86_64.tar.gz
  curl -fsSLO $u/$f; curl -fsSLO $u/$f.sha256; sha256sum -c $f.sha256 && tar xzf $f -C /content/alp --no-same-owner
  curl -fsSL -o proot https://proot.gitlab.io/proot/bin/proot; chmod +x proot  # Ubuntu's own is too old
  cat >/content/in.sh <<'X'
#!/bin/sh
exec /content/dl/proot -0 -r /content/alp -b /dev -b /proc -b /sys -b /etc/resolv.conf -w /root /usr/bin/env -i HOME=/root PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin TERM=xterm-256color LANG=C.UTF-8 "$@"
X
  chmod +x /content/in.sh; /content/in.sh sh -c 'apk add --no-progress -q bash dropbear fzf jq python3 tmux ttyd git curl openssh-client less >/dev/null 2>&1
    mkdir -p /etc/dropbear; dropbearkey -t ed25519 -f /etc/dropbear/dropbear_ed25519_host_key >/dev/null 2>&1; python3 --version; tmux -V' && touch /content/alp/.ready
fi
[ "$1" = agy ] || exit 0
if [ ! -x /content/a/agy ]; then
  curl -fsSL https://antigravity.google/cli/install.sh -o install.sh; mkdir -p /content/a /content/h3/.gemini/antigravity-cli; HOME=/content/hx bash install.sh --dir /content/a >/dev/null 2>&1
  # agy talks to gem.py instead of Google. The key is made up.
  echo '{"modelProvider": "gemini", "altScreenMode": "never", "notifications": false, "enableTelemetry": false, "toolPermission": "always-proceed", "sharedServer": "auto-start"}' >/content/h3/.gemini/antigravity-cli/settings.json
  echo '{"PATH": "/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin", "HOME": "/content/h3", "AGY_CLI_DISABLE_AUTO_UPDATE": "1", "AGY_CLI_HIDE_ACCOUNT_INFO": "1", "GOOGLE_GEMINI_BASE_URL": "http://127.0.0.1:9911",
    "GEMINI_API_KEY": "AIza'$(printf 'Dummy%.0s' 1 2 3 4 5 6 7)'"}' >/content/env.json
fi
if [ ! -x /content/deb12/usr/bin/python3.11 ]; then  # from the image that Docker Hub has
  cd /content/deb12; R=https://registry-1.docker.io/v2/library/debian; A='Accept: application/vnd.oci.image.index.v1+json, application/vnd.docker.distribution.manifest.list.v2+json, application/vnd.oci.image.manifest.v1+json, application/vnd.docker.distribution.manifest.v2+json'
  K=$(curl -fsSL 'https://auth.docker.io/token?service=registry.docker.io&scope=repository:library/debian:pull' | python3 -c 'import json, sys; print(json.load(sys.stdin)["token"])')
  get() { curl -fsSL -H "Authorization: Bearer $K" -H "$A" "$R/$1"; }
  M=$(get manifests/bookworm-slim | python3 -c 'import json, sys; print(next(m["digest"] for m in json.load(sys.stdin)["manifests"] if m["platform"]["architecture"] == "amd64"))')
  get blobs/$(get manifests/$M | python3 -c 'import json, sys; print(json.load(sys.stdin)["layers"][0]["digest"])') | tar xz --no-same-owner; cp /etc/resolv.conf etc/resolv.conf
  /content/dl/proot -0 -r /content/deb12 -b /dev -b /proc -b /sys -w / /usr/bin/env -i HOME=/root PATH=/usr/sbin:/usr/bin:/sbin:/bin sh -c 'apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends python3 ca-certificates' >/dev/null 2>&1
fi
/content/a/agy --version; /content/deb12/usr/bin/python3.11 --version 2>/dev/null || ls /content/deb12/usr/bin/python3.11
