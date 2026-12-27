#!/bin/bash
# Fetch the pinned compiler into work/toolchain. The commit ID covers every file.
set -euo pipefail
top=$(cd "$(dirname "$0")/.." && pwd)
url=https://github.com/chombourger/gcc-linaro-4.9-2015.02-3-x86_64_arm-linux-gnueabihf
commit=008026cdb7e6caab5f567e1c5efe404e2eaa9e89
d=$top/work/toolchain
if [ "$(git -C "$d" rev-parse HEAD 2>/dev/null)" != "$commit" ]; then
  rm -rf "$d"; mkdir -p "$d"; git init -q "$d"
  git -C "$d" fetch -q --depth 1 "$url" "$commit"
  git -C "$d" -c core.hooksPath=/dev/null checkout -q FETCH_HEAD
fi
git -C "$d" fsck --no-dangling
[ -z "$(git -C "$d" status --porcelain)" ] || { echo "toolchain files changed"; exit 1; }
echo "toolchain $commit"
