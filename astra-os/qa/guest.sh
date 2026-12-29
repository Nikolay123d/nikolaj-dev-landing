#!/bin/bash
set -Eeuo pipefail
export DEBIAN_FRONTEND=noninteractive
exec >/dev/ttyS0 2>&1
finish() {
  result=$?
  trap - EXIT
  echo "ASTRA_GUEST_RESULT=$result"
  for f in /var/tmp/astra-guest-evidence/*.json; do
    [ -f "$f" ] || continue
    printf 'ASTRA_JSON %s ' "$(basename "$f")"
    base64 -w0 "$f"; printf '\n'
  done
  sync; poweroff
}
trap finish EXIT
install -d -m 0755 /opt/astra-ci /var/tmp/astra-guest-evidence
tar --no-same-owner -xzf /opt/astra-ci-input.tar.gz -C /opt/astra-ci
# Stock guest directory trust, not a repair. Abort before package launch.
python3 - <<'PY'
import os,stat
from pathlib import Path
for n in ("/","/usr","/usr/share","/usr/share/applications","/usr/bin","/usr/lib","/opt"):
 p=Path(n)
 if not p.exists():continue
 s=p.stat();print("guest trust",n,s.st_uid,oct(stat.S_IMODE(s.st_mode)))
 assert s.st_uid==0 and not s.st_mode&0o022
PY
apt-get -o Acquire::Retries=3 update
apt-get -y install --no-install-recommends ca-certificates curl gpg gpg-agent xvfb xauth openbox dbus-x11 x11-utils python3-xlib python3-gi gir1.2-gtk-3.0 python3-secretstorage python3-cryptography libgl1-mesa-dri mousepad
pin_repo() {
  local url="$1" fpr="$2" ring="$3" tmp
  tmp="$(mktemp -d)"
  curl -fLSs --retry 3 "$url" -o "$tmp/key"
  gpg --homedir "$tmp" --batch --import "$tmp/key"
  gpg --homedir "$tmp" --batch --with-colons --fingerprint "$fpr" | grep -Fx "fpr:::::::::$fpr:"
  gpg --homedir "$tmp" --batch --export "$fpr" > "$tmp/ring"
  test -s "$tmp/ring"
  install -m0644 "$tmp/ring" "/usr/share/keyrings/$ring"
}
pin_repo https://dl.google.com/linux/linux_signing_key.pub EB4C1BFD4F042F6DDDCCEC917721F63BD38B4796 astra-chrome.gpg
pin_repo https://deb.opera.com/archive.key 6C86BE214648376680CA957B11EE8C00B693A745 astra-opera.gpg
printf '%s\n' 'deb [arch=amd64 signed-by=/usr/share/keyrings/astra-chrome.gpg] https://dl.google.com/linux/chrome/deb/ stable main' > /etc/apt/sources.list.d/astra-chrome.list
printf '%s\n' 'deb [arch=amd64 signed-by=/usr/share/keyrings/astra-opera.gpg] https://deb.opera.com/opera-stable/ stable non-free' > /etc/apt/sources.list.d/astra-opera.list
apt-get -o Acquire::Retries=3 update
printf 'opera-stable opera-stable/add-deb-source boolean false\n' | debconf-set-selections
apt-get -y install google-chrome-stable opera-stable
dpkg-query -W -f='${Package} ${Version} ${Status}\n' google-chrome-stable opera-stable mousepad
python3 - <<'PY'
from pathlib import Path
import stat
for n in ("/","/usr","/usr/share","/usr/share/applications","/usr/bin","/usr/lib","/opt"):
 s=Path(n).stat();assert s.st_uid==0 and not s.st_mode&0o022,(n,s.st_uid,oct(stat.S_IMODE(s.st_mode)))
PY
useradd -m -s /bin/bash astraqa
# Dedicated writable test outputs only, no elevated browser, no guest sudo.
chown astraqa:astraqa /var/tmp/astra-guest-evidence
run_as_qa() {
  runuser -u astraqa -- env -i HOME=/home/astraqa USER=astraqa LOGNAME=astraqa PATH=/usr/bin:/bin LANG=C.UTF-8 GDK_BACKEND=x11 XDG_SESSION_TYPE=x11 ASTRA_APP_ROOT=/opt/astra-ci/app ASTRA_EVIDENCE=/var/tmp/astra-guest-evidence "$@"
}
cd /opt/astra-ci
run_as_qa /usr/bin/python3 -B test_gio_desktop_lookup.py
run_as_qa /usr/bin/python3 -B test_mousepad_identity.py
run_as_qa /usr/bin/python3 -B diagnose_desktop_browser.py | tee /var/tmp/astra-guest-evidence/discovery.json
python3 - <<'PY'
import json
d=json.load(open("/var/tmp/astra-guest-evidence/discovery.json"))
for b in ("chrome","opera"):assert len(d[b]["matches"])==1,(b,d[b]["matches"])
PY
cat > /opt/astra-ci/run-native.sh <<'INNER'
#!/bin/bash
set -euo pipefail
test "$(id -u)" -ne 0
export XDG_RUNTIME_DIR="$(mktemp -d)"
export XDG_DATA_HOME="$HOME/profile-$1"
xvfb-run -a -s '-screen 0 1440x960x24 +extension GLX' dbus-run-session -- bash -euo pipefail -c '
openbox >/dev/null 2>&1 &
for i in $(seq 1 50); do
 xprop -root _NET_SUPPORTING_WM_CHECK | grep -q "window id #" && break
 sleep .1
done
if [ "$1" = mousepad ]; then
 ASTRA_WINDOW_TEST=1 timeout 150 /usr/bin/python3 -Bu test_native_desktop_windows.py
else
 ASTRA_DUAL_BROWSER_TEST=1 timeout 180 /usr/bin/python3 -Bu test_native_dual_browser.py
fi
' _ "$1"
INNER
status=0
run_as_qa /bin/bash /opt/astra-ci/run-native.sh mousepad || status=1
/usr/bin/python3 -Bu /opt/astra-ci/probe_guest_sandbox.py &
probe=$!
run_as_qa /bin/bash /opt/astra-ci/run-native.sh browsers || status=1
wait "$probe" || status=1
exit "$status"
