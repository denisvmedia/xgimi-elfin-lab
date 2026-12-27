#!/bin/bash
# Fetch the pinned sources and assemble the kernel tree in work/kernel.
# usage: tools/bootstrap.sh
# Needs about 5 GB of disk space, git, curl, python3 and sha256sum.
set -euo pipefail
export LC_ALL=C
top=$(cd "$(dirname "$0")/.." && pwd)
work=$top/work
k=$work/kernel
mkdir -p "$work/src"

fetch() { # fetch NAME URL COMMIT
  local d=$work/src/$1
  if [ "$(git -C "$d" rev-parse HEAD 2>/dev/null)" != "$3" ]; then
    rm -rf "$d"; git init -q "$d"
    git -C "$d" fetch -q --depth 1 "$2" "$3"
    git -C "$d" -c core.hooksPath=/dev/null checkout -q FETCH_HEAD
  fi
  echo "$1 $(git -C "$d" rev-parse HEAD)"
}
fetch realme https://github.com/realme-kernel-opensource/realme_Smart_TV_4K-kernel-source 4fad23ca0238fed45bc26440f59a993baf84fd61
fetch tcl https://github.com/TCLOpenSource/mt9221 098aa173622fa59a5531b9b01d8f9fc3b0e539f8
tar=$work/src/linux-4.19.79.tar.xz
[ -f "$tar" ] || curl -fsSL -o "$tar" https://cdn.kernel.org/pub/linux/kernel/v4.x/linux-4.19.79.tar.xz
echo "f1143564364f278ba0893a7813afc02da6ecef6d5de147bd5011aa3cc1634b34  $tar" | sha256sum -c -

rm -rf "$k"; mkdir "$k"; cd "$k"
git init -q -b elfin .
git -C "$work/src/realme" archive HEAD | tar x
# realme published its tree after an arm64 build
find . -type f \( -name '*.o' -o -name '*.a' -o -name '*.ko' -o -name '.*.cmd' \) -not -path './.git/*' -delete
# mstar2 is missing in the realme source, TCL has it
rm -rf drivers/mstar2
cp -a "$work/src/tcl/drivers/mstar2" drivers/mstar2
# genlink.sh layout: platform code lives in mstar2, arch/arm/mach-* are links
for c in drivers/mstar2/hal/*/cpu/arm; do
  chip=$(echo "$c" | cut -d/ -f4)
  rm -rf "arch/arm/mach-$chip"
  ln -s "../../$c" "arch/arm/mach-$chip"
done
xargs -a "$top/config/realme-generated-files.txt" -d '\n' rm -f
# an empty include/config is enough for kbuild to call the tree dirty
find . -mindepth 1 -type d -empty -not -path './.git/*' -delete
# pairs like xt_MARK.h and xt_mark.h overwrote each other before publication
python3 -I - "$tar" "$k" <<'PY'
import collections, os, sys, tarfile
tar, dst = sys.argv[1:]
with tarfile.open(tar) as t:
    members = [m for m in t.getmembers() if m.isfile()]
    groups = collections.defaultdict(list)
    for m in members:
        groups[m.name.lower()].append(m)
    for g in groups.values():
        if len(g) > 1:
            for m in g:
                with open(os.path.join(dst, m.name.split("/", 1)[1]), "wb") as f:
                    f.write(t.extractfile(m).read())
PY
grep -rlIm1 '^#!' scripts arch/arm | xargs chmod +x
g() { git -c core.hooksPath=/dev/null -c user.name=bootstrap -c user.email=bootstrap@localhost "$@"; }
g add -Af .
g commit -q -m "Assemble the base tree from realme, TCL and Linux 4.19.79"
g am -q --keep-cr "$top"/patches/*.patch
echo "tree $(git rev-parse 'HEAD^{tree}')"
