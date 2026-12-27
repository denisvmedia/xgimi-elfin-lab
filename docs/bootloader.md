# Bootloader, unlocking and recovery

Nothing here was run on the device. It comes from the properties of a running projector
and from the strings and code inside the official 2.6.139 firmware (`MBOOT` partition).
Treat every "likely" as unconfirmed until it is checked on hardware.

## Confirmed state

| | |
|---|---|
| Verified Boot | `ro.boot.verifiedbootstate=green` |
| Device state | `ro.boot.vbmeta.device_state=locked` |
| dm-verity | `ro.boot.veritymode=enforcing` |
| OEM unlock in Android | none: `ro.oem_unlock_supported` empty, no `frp` partition, no OEM-unlock service |
| Build | `user` / `release-keys` |

## What the bootloader contains

- **A fastboot mode.** Strings: `Enter into the fastboot mode.`, `fastboot: processing commands ...`,
  `Listening for fastboot transfer on %s`, variables `version-bootloader`, `max-download-size 0x5000000`.
- **The standard unlock protocol:** `get_unlock_ability`, `flashing unlock`, `flashing unlock_critical`,
  with `flashing bootloader-related partitions has its own risk` and `device locked, forbid to write flash.`
- **Device-state storage:** `avb_setDeviceState`, `write_device_state`, `set_device_state [value]` (lock=1, unlock=0),
  and a `dump` of device state and rollback index. The state and AVB rollback index live in RPMB.
- **A full AVB stack:** `validate_vbmeta_public_key`, `get_vbmeta_digest`, `avb_slot_verify`-style code,
  `androidboot.verifiedbootstate=%s`, rollback-index read/write.
- **USB device mode for fastboot:** `USB_OTG_SOFTWARE_ID`, `OTG Base`. The USB port switches to device
  (gadget) role to talk to a PC.

## Open questions and the evidence for each

### 1. Can the bootloader be unlocked with `fastboot flashing unlock`?
**Likely no.** Android cannot show the "Allow OEM unlocking" switch here
(`ro.oem_unlock_supported` is empty and there is no FRP partition), so `get_unlock_ability`
most likely returns 0 and `flashing unlock` ends in `device locked, forbid to write flash.`
Not confirmed yet: the value `get_unlock_ability` actually returns on this unit.

### 2. Does the bootloader verify the boot image at run time?
**Maybe not.** The official update script sets `setenv verify n` and `setenv devicestate lock`,
and the boot command is a plain `mmc read.p boot; bootm` with no explicit verify step.
If `verify n` disables the AVB check at boot, then `verifiedbootstate=green` is cosmetic and a
modified boot image would run without unlocking. This matches reports that the Elfin is rooted
with a Magisk-patched boot.img rather than by unlocking.
Not confirmed yet: whether `do_bootm` consults `verify` and skips AVB, or verifies regardless.

### 3. Is a repacked firmware `.bin` accepted over the USB upgrade?
**Unknown.** The USB upgrade (long-press power, file on a FAT32 stick) checks a
`Full Usb Upgrade Bin CRC_value`. Whether it also checks a signature beyond the CRC decides
whether a `.bin` with a modified boot partition installs. The community `mstar-bin-tool` fork
repacks these images; checking whether its output installs would answer this.

### 4. How do you enter fastboot, physically?
**Likely `adb reboot bootloader`, then USB to a PC.** The bootloader honors a one-shot
`reboot-bootloader` flag and switches the USB port to device mode (OTG). The Elfin has one
USB-A port, so a PC connection needs an A-to-A cable and that port in device role.
Not confirmed yet: that `adb reboot bootloader` lands in fastboot (not recovery), and the exact
cable and port.

### 5. Is entering fastboot reversible without reflashing?
**Yes, as far as the code shows.** `fastboot reboot` returns to a normal boot, and the bootloader
clears the one-shot flag (`setenv reboot-bootloader 0; saveenv`). Entering fastboot writes only
that flag and the environment (a routine `saveenv`); it does **not** wipe user data. A data wipe
needs an explicit `erase`/unlock, which the locked state refuses. So a read-only look is safe:
enter, read variables, `fastboot reboot`.

## Read-only check to run next (needs someone at the projector)

This only reads and is reversible. If it hangs in fastboot, `fastboot reboot` or a power cycle
returns to normal.

```
adb reboot bootloader
fastboot getvar unlocked
fastboot getvar all
fastboot oem device-info      # many MStar bootloaders answer this
fastboot reboot
```

Expected if unlock is blocked: `unlocked: no` and `get_unlock_ability` 0.

## Official recovery

XGIMI links the firmware for the Elfin on its [support page](https://us.xgimi.com/pages/elfin-support),
including 2.6.139 for XL03A, with an
[installation guide](https://cdn.shopify.com/s/files/1/0262/9838/4432/files/Firmware_Installation_Guide-Home-EN-V1.0.pdf):
copy the file to a FAT32 USB stick, plug it in, hold power 5–7 seconds while the projector is off,
release when the fan gets loud. This is a full reinstall: the script recreates the partition table,
erases user data, and rewrites `factory_a`, `xgimiconfig` and `xgimisps`. It is the way back from a
bad flash, not a repair of single files, so keep a copy of the firmware offline.

## Asking XGIMI for a developer unlock

XGIMI has no public unlock page. A request should go to their support with the model and firmware,
and ask specifically for a developer unlock method or an unlock token for this bootloader. A draft
for the source code is in [gpl-request.md](gpl-request.md); an unlock request is separate, and XGIMI
may decline it. There is no evidence either way yet that they offer one.
