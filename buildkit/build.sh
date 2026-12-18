#!/usr/bin/env bash
set -Eeuo pipefail
KIT="$(cd -- "$(dirname -- "$0")" && pwd)"
WORK="$HOME/b9-custom-moonlight-v0.5.3"
SDK="$WORK/arm-webos-linux-gnueabi_sdk-buildroot"
mkdir -p "$WORK" "$KIT/output"
# Fresh isolated checkout avoids clobbering a previously patched WSL source.
SRC="$(mktemp -d "$WORK/moonlight-tv-XXXXXX")"
exec > >(tee "$KIT/output/build.log") 2>&1
trap 'echo "Build failed at line $LINENO. See output/build.log."' ERR
[[ $(uname -m) == x86_64 ]] || { echo 'Requires x86_64 Linux or WSL.'; exit 1; }
SUDO=(); if [[ $EUID != 0 ]]; then SUDO=(sudo); fi
"${SUDO[@]}" apt-get update
"${SUDO[@]}" apt-get install -y git curl ca-certificates build-essential cmake pkg-config python3 gawk xz-utils unzip file binutils
if ! command -v ares-package >/dev/null; then
  mkdir -p "$WORK/tools"
  python3 - "$WORK/tools" <<'PY'
import json, pathlib, urllib.request, sys, re
out=pathlib.Path(sys.argv[1])
url='https://api.github.com/repos/webosbrew/ares-cli-rs/releases/tags/v0.7.0'
with urllib.request.urlopen(url) as r: release=json.load(r)
a=[x for x in release['assets'] if x['name'].startswith('ares-package_') and x['name'].endswith('.deb') and re.search(r'(amd64|x86_64)',x['name'])]
if len(a)!=1: raise SystemExit('Cannot uniquely identify amd64 ares-package asset: '+str([x['name'] for x in release['assets']]))
with urllib.request.urlopen(a[0]['browser_download_url']) as r: (out/'ares-package.deb').write_bytes(r.read())
PY
  "${SUDO[@]}" apt-get install -y "$WORK/tools/ares-package.deb"
fi
if [[ ! -x "$SDK/relocate-sdk.sh" ]]; then
  curl -fL --retry 3 'https://github.com/openlgtv/buildroot-nc4/releases/download/webos-b17b4cc/arm-webos-linux-gnueabi_sdk-buildroot.tar.gz' -o "$WORK/sdk.tar.gz"
  tar -xzf "$WORK/sdk.tar.gz" -C "$WORK"
fi
if [[ ! -f "$WORK/sdk-relocated" ]]; then
  (cd "$SDK"; ./relocate-sdk.sh)
  touch "$WORK/sdk-relocated"
fi
if [[ ! -d "$SRC/.git" ]]; then
  git clone --branch v1.6.36 --recurse-submodules https://github.com/mariotaku/moonlight-tv.git "$SRC"
fi
cd "$SRC"
[[ $(git rev-parse HEAD) == "$(git rev-list -n 1 v1.6.36)" ]] || { echo 'Unexpected source revision. Refusing to modify.'; exit 1; }
git submodule update --init --recursive
python3 "$KIT/patch_source.py" "$SRC"
python3 "$KIT/patch_ac3.py" "$SRC"
python3 "$KIT/patch_smp_ac3.py" "$SRC"
python3 "$KIT/patch_ac3_lowlatency.py" "$SRC"
cc -std=c99 -Wall -Wextra -Werror "$KIT/test_b9_smp_clock.c" -o "$WORK/test_b9_smp_clock"
"$WORK/test_b9_smp_clock"
bash "$KIT/build-ac3-ffmpeg.sh" "$SDK" "$WORK" "$KIT/output"
export TOOLCHAIN_FILE="$SDK/share/buildroot/toolchainfile.cmake"
[[ -f "$TOOLCHAIN_FILE" ]]
# Avoid relying on a global CI setting. Upstream will update submodules if needed.
unset CI || true
bash scripts/webos/easy_build.sh -DCMAKE_BUILD_TYPE=Release -DB9_AC3_PREFIX="$WORK/b9-ffmpeg-install"
IPK="$SRC/dist/com.b9custom.moonlight.lowlatency_0.5.3_arm.ipk"
[[ -s "$IPK" ]] || { echo 'Expected custom IPK missing. Inspect dist/.'; exit 1; }
cp "$IPK" "$KIT/output/"
git diff > "$KIT/output/source.patch"
git -C third_party/ss4s add -N modules/webos/smp/src/b9_smp_clock.h
git -C third_party/ss4s diff > "$KIT/output/ss4s.patch"
git -C third_party/commons diff > "$KIT/output/commons.patch"
git rev-parse HEAD > "$KIT/output/upstream-commit.txt"
git submodule status --recursive > "$KIT/output/submodules.txt"
sha256sum "$KIT/output/$(basename "$IPK")" | tee "$KIT/output/sha256.txt"
echo "Built: $KIT/output/$(basename "$IPK")"
echo 'No installation on the TV was performed.'

