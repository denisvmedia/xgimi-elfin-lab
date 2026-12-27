# Rebuilding the kernel

## Sources

| Part | Source | Commit |
|---|---|---|
| Linux 4.19.79 with the vendor changes | [realme Smart TV 4K](https://github.com/realme-kernel-opensource/realme_Smart_TV_4K-kernel-source) | `4fad23ca0238` |
| `drivers/mstar2`, missing in the realme source | [TCL mt9221](https://github.com/TCLOpenSource/mt9221), Linux 4.19.116 | `098aa173622f` |
| 26 files with names that differ only in case | [linux-4.19.79.tar.xz](https://cdn.kernel.org/pub/linux/kernel/v4.x/linux-4.19.79.tar.xz) | |
| Two small power management functions | [Fire TV t31 kernel](https://github.com/davift/FireOS_FireTV_and_FireStick) | `224f8510bd73` |
| Two shared memory changes in the TEE driver | Linux stable `b4a661b4212b`, mainline `59a135f6fb66` | |
| Kernel config | the projector itself | |

## Build

You need git, curl, python3, make, bc, bison, flex, the OpenSSL headers, bubblewrap and about 10 GB of disk space.

    tools/fetch_toolchain.sh
    tools/bootstrap.sh
    tools/build.sh work/toolchain
    tools/check_build.py

The stock kernel was built with Linaro GCC 4.9-2014.11. That release is no longer online at Linaro. I used [Linaro GCC 4.9-2015.02](https://github.com/chombourger/gcc-linaro-4.9-2015.02-3-x86_64_arm-linux-gnueabihf), a third-party copy that `fetch_toolchain.sh` pins to one commit. The build runs in a sandbox without network access.

The results are in `work/out`: `arch/arm/boot/zImage`, `vmlinux` and `Module.symvers`.

## Compare with the stock kernel

`tools/check_build.py` needs nothing from the projector. It compares the build with `config/stock-required-crcs.tsv`, a list of the checksums that the stock modules use. With the stock files you can check that list and compare everything:

The stock kernel is built with `CONFIG_MODVERSIONS`. Every exported symbol has a checksum of its types, and a module loads only when all checksums that it uses are equal.

    tools/fetch_stock.py
    tools/stock_symvers.py work/stock/boot.img work/stock/kernel
    tools/compat_report.py work/stock/modules work/out/Module.symvers work/stock/kernel/Module.symvers report.md

`stock_symvers.py` reads the checksums out of the stock boot image. As a check of the method, the stock modules compared with the stock kernel give 834 of 834.

The rebuilt kernel also gives 834 of 834. Of the 10138 exports that both kernels have, 10134 are equal. The stock modules do not use the other four: `_mdrv_alsa_hook_device`, `mstar_cust_pwrkey_handler`, `MIRC_Decoder_Register` and `MIRC_Decoder_UnRegister`. One stock export, `log_dev_write_by_driver`, is missing.

## Differences from the stock config

`tools/check_build.py` treats "absent" and "is not set" as the same (both off), then
allows only the differences listed in `config/known-config-differences.txt`. Anything
else fails, so a real regression such as `CONFIG_KCOV=y` or `CONFIG_RANDSTRUCT=y` is
caught. After normalizing, the kernel config has exactly one real difference:

- **The exFAT driver is missing** (`EXFAT_FS`, `EXFAT_VIRTUAL_XATTR`, `EXFAT_DEFAULT_IOCHARSET`,
  `EXFAT_VIRTUAL_XATTR_SELINUX_LABEL`). It is not in any public source tree.

Two more entries are allowed as host-compiler artifacts, not kernel changes:
`CONFIG_GCC_PLUGINS` and `CONFIG_PLUGIN_HOSTCC` depend on the build machine's compiler
and appear on a full toolchain (CI) but not on a minimal one. They enable only the
plugin infrastructure; no individual plugin is selected, and any that were would be
unlisted and fail.

## What the checksums do not show

- They compare types, not behavior. TCL's `mstar2` is newer than the one XGIMI used, so drivers can act differently behind the same interface. Power management, suspend and resume are the most likely places.
- Functions that are not exported are not compared.
- The kernel has never run, on hardware or in an emulator.
- There is no device tree source for this board. The compiled one is in the official firmware. The closest source in the tree is `m7632_an.main_dts`.
