#!/usr/bin/env bash
# Optional genuine vendor package smoke on a disposable GitHub-hosted CI runner.
# No user computer. No browser profile/extension/global NativeMessaging change.
set -euo pipefail
[[ "${GITHUB_ACTIONS:-}" == true && "${CI:-}" == true && "$EUID" != 0 ]] || { echo 'Disposable GitHub CI only'; exit 2; }
: "${ASTRA_APP_ROOT:?Set exact candidate app source}" "${ASTRA_EVIDENCE:?Set evidence directory}"
HERE="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$ASTRA_EVIDENCE"
sudo apt-get -o Acquire::Retries=3 update
sudo apt-get install -y xvfb xauth imagemagick python3-gi gnupg
# Chrome Stable is normally provided on GitHub Ubuntu runners. If absent, use
# official Google HTTPS download .deb, inspect package identity, record hash.
if ! dpkg-query -W -f='${Status}' google-chrome-stable 2>/dev/null | grep -q 'install ok installed'; then
  deb="$(mktemp --suffix=.deb)"
  if curl --fail --location --proto '=https' --max-time 120 https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb -o "$deb" &&
      [[ "$(dpkg-deb -f "$deb" Package)" == google-chrome-stable && "$(dpkg-deb -f "$deb" Architecture)" == amd64 ]]; then
    chmod 0644 "$deb"
    sha256sum "$deb" > "$ASTRA_EVIDENCE/chrome-package.sha256"
    sudo apt-get -y install "$deb" || true
  fi
  rm -f "$deb"
fi
# Official Opera APT source. Verify documented 2025 fingerprint before install.
# Ref https://deb.opera.com/manual.html (expires 2027-05-19)
if ! dpkg-query -W -f='${Status}' opera-stable 2>/dev/null | grep -q 'install ok installed'; then
  t="$(mktemp -d)"
  if curl --fail --location --proto '=https' --max-time 45 https://deb.opera.com/archive.key -o "$t/opera.key" &&
     gpg --batch --show-keys --with-colons "$t/opera.key" | awk -F: '$1=="pub"{n++} $1=="fpr" && !seen++{fp=$10} END{if(n==1)print fp}' | grep -qx '6C86BE214648376680CA957B11EE8C00B693A745'; then
    gpg --batch --yes --dearmor --output "$t/opera.gpg" "$t/opera.key"
    sudo install -m 0644 "$t/opera.gpg" /usr/share/keyrings/astra-ci-opera.gpg
    echo 'deb [signed-by=/usr/share/keyrings/astra-ci-opera.gpg] https://deb.opera.com/opera-stable/ stable non-free' | sudo tee /etc/apt/sources.list.d/astra-ci-opera.list >/dev/null
    sudo apt-get -o Acquire::Retries=3 update && sudo DEBIAN_FRONTEND=noninteractive apt-get -y install opera-stable || true
  else
    echo 'Opera official key/package not verified; no install' > "$ASTRA_EVIDENCE/opera-install-blocked.txt"
  fi
  rm -rf "$t"
fi
for browser in chrome opera; do
  timeout 90 xvfb-run -a -s '-screen 0 1280x900x24' dbus-run-session -- /usr/bin/python3 "$HERE/vendor_browser_smoke.py" "$browser" --app-root "$ASTRA_APP_ROOT" --evidence "$ASTRA_EVIDENCE"
done
