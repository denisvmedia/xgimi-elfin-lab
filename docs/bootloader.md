# Bootloader, unlocking and recovery

Nothing here was run on the device. It comes from the properties of a running projector
and from the strings and code inside the official 2.6.139 firmware (`MBOOT` partition).
Treat every "likely" as unconfirmed until it is checked on hardware.

## What is confirmed, and what is only inferred

Grading matters here. Reading strings out of a bootloader binary is not the same as
watching it run, and a kernel config is not proof that a port is wired a certain way.

### Confirmed (from the running projector)
- **Bootloader locked.** `ro.boot.verifiedbootstate=green`, `ro.boot.vbmeta.device_state=locked`,
  `ro.boot.veritymode=enforcing`, build `user` / `release-keys`.
- **Android cannot offer "Allow OEM unlocking".** `ro.oem_unlock_supported` is empty and there is
  no `frp` partition.
- **The stock kernel runs a USB device (gadget) mode.** `CONFIG_USB_OTG`, `CONFIG_USB_GADGET`,
  `CONFIG_USB_GADGET_MSB250X`, `CONFIG_USB_CONFIGFS` (FunctionFS, mass storage); props
  `sys.usb.controller=Mstar-udc`, `sys.usb.state=adb`, `sys.usb.config=adb`; `/sys/class/udc`
  present. So the SoC drives a USB device link, and right now it carries adb.
  What this does **not** prove: that the device link is exposed on the external USB-A port, or
  that it is available in the bootloader.

### Inferred from the firmware binary (static analysis only, not run)
- The bootloader has a **fastboot mode**: `Enter into the fastboot mode.`,
  `Listening for fastboot transfer on %s`, `version-bootloader`, `max-download-size 0x5000000`.
- It has the **unlock protocol**: `get_unlock_ability`, `flashing unlock`, `flashing unlock_critical`,
  `device locked, forbid to write flash.`
- It mentions **device-state and AVB** calls: `avb_setDeviceState`, `write_device_state`,
  `set_device_state`, `validate_vbmeta_public_key`, rollback-index read/write. Where the state is
  stored (RPMB is the usual place) is not proven here.
- Fastboot uses **USB device/OTG** mode: `USB_OTG_SOFTWARE_ID`, `OTG Base`.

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
**Not established.** The code suggests it should be: `fastboot reboot` returns to a normal boot,
the entry flag is one-shot (`setenv reboot-bootloader 0; saveenv`), and entering writes only that
flag and the env, with no data wipe (a wipe needs an explicit `erase`/unlock that the locked state
refuses). But none of this is reversible in practice until a PC can actually talk to the
bootloader. If the external port does not expose the device link in the bootloader, the projector
could sit in fastboot with no way to send `fastboot reboot`; whether a power cycle then returns to
a normal boot is itself unconfirmed. So entering the bootloader is **not** a safe step yet.

## The next step that is actually safe: test the USB link under Android

Before any reboot, find out whether a PC can see the projector's device link on the external
USB port while Android keeps running. This changes nothing and needs no settings change.

1. Connect the projector's USB-A port to a PC. The device side is USB-A, so this needs a
   USB-A-to-A cable.
2. On the PC, watch for a new USB device (`lsusb`, or `dmesg`), and run `adb devices`: the current
   adb link is over the network, so a new entry here means adb is now also reachable over USB.

- If the PC enumerates the projector, the external port carries the device link. Reaching the
  bootloader's fastboot over the same port then becomes a reasoned next step (still with the
  reversibility caveat above), and it can be studied with a PC attached the whole time.
- If nothing appears, the external port is host-only and the device link is on another connector.
  Fastboot may then be out of reach without opening the case, and that is worth knowing before any
  reboot.

Only after a link is proven does the read-only fastboot look below make sense, with the PC
attached so `fastboot reboot` is always available:

```
adb reboot bootloader
fastboot getvar unlocked
fastboot getvar all
fastboot oem device-info
fastboot reboot
```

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

## USB topology (read from the running projector)

Found over the network adb session, read-only. Resolves open question 1 in part:
the hardware has a role-switchable port, but reaching it needs a settings change, not a reboot.

- **Four host controllers and one device controller.** Platform devices: `Mstar-ehci-1..4`,
  `Mstar-otg`, `Mstar-udc`. `/sys/class/udc` has `Mstar-udc`.
- **The network link is on a host controller.** `eth1` (the Realtek USB 10/100 adapter that
  carries adb now) sits at `Mstar-ehci-1/usb1/1-1/1-1.4` — behind an internal hub, host side.
- **One OTG port can switch roles by software.** Kernel `CONFIG_MS_OTG_ENABLE=y`,
  `CONFIG_USB_MS_OTG=y`, `CONFIG_MS_OTG_SOFTWARE_ID=y`; bootloader prints
  `otg mode is switched to host` / `... to device`. The role is a software ID, not a physical pin.
- **It is forced to host now.** The dump shows `USB_OTG_SOFTWARE_ID=host`.
- **The driver confirms the switch.** `drivers/usb/phy/phy-ms-usb.c` exposes a `software_id`
  sysfs attribute (root-only): writing `0` sets host, `1` sets device
  (`set_software_id`: "set ID = 1 (device)"). This is what the XGIMI Developer-options
  **OTG switch** (`enable_otg`, `nowusbMode`) flips.

**So:** the external USB-A port is almost certainly the `Mstar-otg` port (the only role-switchable
one; the Realtek is on a host-only hub), and it currently acts as a host, which is why a PC sees
nothing. To make it a device needs `software_id=1` — reachable without root through the
Developer-options OTG toggle, and reversible by toggling back.

Not confirmed: that the physical USB-A maps to `Mstar-otg` rather than a host hub port (the DTB
nodes are stubs with no port map), and that device mode also applies in the bootloader, not only
under Android.

### The safe experiment (a reversible settings change, not read-only)
In Developer options, turn the OTG / USB mode switch to device, connect USB-A-to-A to a PC, and
check `adb devices` / `lsusb` for a new USB entry. Turn it back afterwards. This stays in Android,
does not reboot, and does not touch the bootloader.
