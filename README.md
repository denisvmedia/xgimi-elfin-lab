# XGIMI Elfin lab

Notes, tools and patches for the first XGIMI Elfin projector (model XL03A, 2021). Most notes describe firmware 2.6.139 (Android 10). This is an unofficial project, not connected with XGIMI, MediaTek, TCL or realme.

## Results

- **The projector runs Android 11.** On one unit, the shared 3.22.314 package from the HORIZON Pro worked. XGIMI does not support this, and a failed flash can brick the projector. [What happened, and the risks](docs/android11-update.md).
- **The kernel can be rebuilt from public sources.** The result has the same version string and the same symbol checksums that all 28 stock kernel modules expect: 834 of 834. [How](docs/kernel.md), [module by module](docs/crc-compat.md).
- **The network drops every 30 minutes come from the router.** Android 10 drops the whole connection when a router withdraws its IPv6 route for a second. On Wi-Fi that takes 6.8 seconds. [Details and fixes](docs/network.md).
- **The bootloader has a fastboot mode.** Whether it can be unlocked is unknown. [What is known](docs/bootloader.md).

## Status

| Level | State | Checked by |
|---|---|---|
| Builds from public sources | [![Kernel build](https://github.com/denisvmedia/xgimi-elfin-lab/actions/workflows/build.yml/badge.svg)](https://github.com/denisvmedia/xgimi-elfin-lab/actions/workflows/build.yml) | CI, from scratch on every change |
| Module interface equals the stock firmware | 834 of 834 symbols, 28 of 28 modules | CI, `tools/check_build.py` |
| Behaves like the stock kernel | **Unknown** | Nothing yet |
| Runs on the projector | **Never tried** | Nothing yet. The bootloader is locked |

The kernel here is built for firmware 2.6.139. Firmware 3.22.314 has a different kernel (4.19.195). Equal checksums do not prove that a kernel works. Do not flash anything from this repository.

## Contents

| Path | What |
|---|---|
| `docs/hardware.md` | Hardware, system and the XGIMI services |
| `docs/kernel.md` | Where the kernel source comes from, how to build it, what differs from stock |
| `docs/network.md` | The network problem, with evidence |
| `docs/bootloader.md` | Verified Boot, fastboot and the official recovery |
| `docs/android11-update.md` | The update to Android 11: analysis, result and problems afterwards |
| `docs/gpl-request.md` | Source code request for XGIMI |
| `patches/` | One patch per change, each with its reason |
| `config/` | The stock kernel config, the checksums that the stock modules need, and the known differences |
| `tools/` | Assembly, build, checksum comparison and the network test |

## What is not here

No stock modules, firmware or bootloader files. This command reads the boot image and the 28 modules out of the official firmware on the XGIMI server and checks them. It downloads only the parts it needs:

    tools/fetch_stock.py

The firmware is linked on the [XGIMI support page](https://us.xgimi.com/pages/elfin-support).

## License

The kernel patches and the config follow the Linux kernel, GPL-2.0-only. The tools and documents are under the same license, see `COPYING`.
