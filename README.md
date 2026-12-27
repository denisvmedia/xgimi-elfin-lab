# XGIMI Elfin lab

Notes, tools and patches for the first XGIMI Elfin projector (model XL03A, 2021, firmware 2.6.139). This is an unofficial project, not connected with XGIMI, MediaTek, TCL or realme.

## Results

- **The kernel can be rebuilt from public sources.** The result has the same version string and the same symbol checksums that all 28 stock kernel modules expect: 834 of 834. [How](docs/kernel.md), [module by module](docs/crc-compat.md).
- **The network drops every 30 minutes come from the router.** Android 10 drops the whole connection when a router withdraws its IPv6 route for a second. On Wi-Fi that takes 6.8 seconds. [Details and fixes](docs/network.md).
- **The bootloader has a fastboot mode.** Whether it can be unlocked is unknown. [What is known](docs/bootloader.md).

The rebuilt kernel has **never been started**. The bootloader is locked, and equal checksums do not prove that a kernel works. Do not flash anything from this repository.

## Contents

| Path | What |
|---|---|
| `docs/hardware.md` | Hardware, system and the XGIMI services |
| `docs/kernel.md` | Where the kernel source comes from, how to build it, what differs from stock |
| `docs/network.md` | The network problem, with evidence |
| `docs/bootloader.md` | Verified Boot, fastboot and the official recovery |
| `docs/gpl-request.md` | Source code request for XGIMI |
| `patches/` | One patch per change, each with its reason |
| `config/` | The stock kernel config, read from `/proc/config.gz` |
| `tools/` | Assembly, build, checksum comparison and the network test |

## What is not here

No stock modules, firmware or bootloader files. Take the modules from your own projector:

    adb shell ls /vendor/lib/modules
    adb exec-out cat /vendor/lib/modules/NAME.ko > modules/NAME.ko

The firmware is linked on the [XGIMI support page](https://us.xgimi.com/pages/elfin-support).

## License

The kernel patches and the config follow the Linux kernel, GPL-2.0-only. The tools and documents are under the same license, see `COPYING`.
