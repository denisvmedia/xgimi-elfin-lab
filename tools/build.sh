#!/bin/bash
# Build work/kernel with the stock Elfin config, offline, in a bubblewrap sandbox.
# usage: tools/build.sh TOOLCHAIN_DIR [make targets]     default target: zImage
#   TOOLCHAIN_DIR  an ARM hard-float or soft-float GCC 4.9 with bin/*-gcc
#   HOSTTOOLS      optional directory with usr/bin/{bison,flex,m4} and usr/include
#   SKIP_CONFIG=1  keep work/out as it is and continue
set -euo pipefail
top=$(cd "$(dirname "$0")/.." && pwd)
work=$top/work
tc=$(cd "$1" && pwd)
shift
gcc=$(find "$tc/bin" -name '*-gcc' | head -1)
prefix=$(basename "${gcc%gcc}")
ht=${HOSTTOOLS:-/usr}
mkdir -p "$work/out"
extra=()
[ "$ht" = /usr ] || extra=(--setenv M4 /ht/usr/bin/m4 --setenv BISON_PKGDATADIR /ht/usr/share/bison)
sandbox() {
  bwrap --unshare-all --die-with-parent \
    --ro-bind /usr /usr --ro-bind /etc/alternatives /etc/alternatives \
    --symlink usr/bin /bin --symlink usr/lib /lib --symlink usr/lib64 /lib64 \
    --ro-bind "$tc" /tc --ro-bind "$ht" /ht \
    --bind "$work/kernel" /src --bind "$work/out" /out \
    --dev /dev --proc /proc --tmpfs /tmp \
    --setenv PATH /tc/bin:/ht/usr/bin:/usr/bin "${extra[@]}" \
    --setenv KBUILD_BUILD_USER nobody --setenv KBUILD_BUILD_HOST android-build \
    --setenv KBUILD_BUILD_VERSION 1 \
    --setenv KBUILD_BUILD_TIMESTAMP "Fri Oct 21 21:14:56 HKT 2022" \
    --chdir /src "$@"
}
# LOCALVERSION= stops setlocalversion from adding a second "+" for the git tree.
# The vendor makefiles need bash.
mk() {
  sandbox nice -n 15 make SHELL=/bin/bash CONFIG_SHELL=/bin/bash LOCALVERSION= \
    ARCH=arm CROSS_COMPILE="$prefix" O=/out \
    HOSTCFLAGS="-O2 -std=gnu11 -fcommon -w -I/ht/usr/include -I/ht/usr/include/x86_64-linux-gnu" \
    HOSTLDFLAGS="-L/ht/usr/lib/x86_64-linux-gnu" "$@"
}
stock=$top/config/elfin-2.6.139.config
if [ "${SKIP_CONFIG:-0}" != 1 ]; then
  rm -rf "$work/out"; mkdir -p "$work/out"
  cp "$stock" "$work/out/.config"
  # new in the TCL mstar2 with "default y", unknown to the stock config
  echo '# CONFIG_MTK_MIU_BW is not set' >> "$work/out/.config"
  # GCC plugins depend on the host compiler, not on the kernel; the stock
  # config has them off. Pin them so the build does not vary by machine.
  echo "# CONFIG_GCC_PLUGINS is not set" >> "$work/out/.config"
  mk olddefconfig
fi
options() { grep -E '^(CONFIG|# CONFIG)' "$1" | sort; }
diff <(options "$stock") <(options "$work/out/.config") | grep '^[<>]' > "$work/config-drift.txt" || true
mk -j"$(nproc)" "${@:-zImage}"
