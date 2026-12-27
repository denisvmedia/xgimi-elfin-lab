# Bootloader, unlocking and recovery

The bootloader itself was not entered. The facts come from a running projector, from one
reboot with the USB OTG switch on, and from the official 2.6.139 firmware (`MBOOT` partition).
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
  What this does **not** prove: that the device link works on the external USB-A port, or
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
**Unknown.** `adb reboot bootloader` is the likely way in. The external port
is set to device mode under Android now, but no computer has been connected to it yet, in Android or
in the bootloader.

### 5. Is entering fastboot reversible without reflashing?
**Not established.** The code suggests it should be: `fastboot reboot` returns to a normal boot,
the entry flag is one-shot (`setenv reboot-bootloader 0; saveenv`), and entering writes only that
flag and the env, with no data wipe (a wipe needs an explicit `erase`/unlock that the locked state
refuses). But none of this is reversible in practice until a PC can actually talk to the
bootloader. If the external port does not expose the device link in the bootloader, the projector
could sit in fastboot with no way to send `fastboot reboot`; whether a power cycle then returns to
a normal boot is itself unconfirmed. So entering the bootloader is **not** a safe step yet.

## Before a computer goes on the USB-A port

The voltage on the port has not been measured. Two simple observations suggest that it is off in device
mode (see below), but it could come back during a start, when the bootloader looks for a USB disk. Use a
cable or adapter that does not connect the 5 V line, plug it in only after Android has started, and
unplug it before every reboot.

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

## USB port and the OTG switch

### Confirmed on the projector

- The external USB-A port is root port 1 of `Mstar-ehci-1`. A mouse plugged straight into it appears
  at `Mstar-ehci-1/usb1/1-1`. An external hub with Ethernet was at the same place before.
- The kernel was started with `USB_OTG_SOFTWARE_ID=host`.
- Developer options has a switch **Enable USB OTG**, with the note "Work after reboot", in the
  Debugging section right below USB debugging. It is visible on this XL03A with firmware 2.6.139.

### From the code

- In the realme source, the OTG driver (`phy-ms-usb.c`) and `Mstar-ehci-1` (`ehci-mstar.c`) use the
  same registers: USBC0, UHC0 and UTMI0. So the role switch should act on the external port.
- In the settings app, `USB_MODE_HOST` is 0 and `USB_MODE_DEVICE` is 1. Turning the switch **on** saves
  mode 1, device, and offers a reboot. Turning it off saves 0 and offers none.
- The role comes from the boot argument `USB_OTG_SOFTWARE_ID=host|device`. The bootloader has the
  messages "otg mode is switched to host" and "... to device", and the test below shows that the saved
  mode ends up in the argument. The switch does not change the role of a running system.

The name is misleading: "Enable USB OTG" means device mode, and USB disks, mice and Ethernet adapters
stop working on the port after the next reboot. Turn the switch off and reboot to get them back.

### Test: reboot with the switch on

Read over Wi-Fi adb before and after, with no computer on the port.

| | Host mode | Device mode |
|---|---|---|
| Boot argument | `USB_OTG_SOFTWARE_ID=host` | `USB_OTG_SOFTWARE_ID=device` |
| Bus of the external port (EHCI-1) | mouse at `1-1` | root hub only |
| `sys.usb.ffs.ready` | 0 | 1 |
| Internal camera (EHCI-2) and Wi-Fi chip (EHCI-3) | present | present |
| Link to a computer | disconnected | disconnected |

It was not recorded whether the mouse was plugged in during the second capture, so the empty bus alone
proves little. The boot argument is the solid evidence: it confirms that the switch sets the role for the
next start. `ffs.ready=1` means that adb is
ready on the Android side. It does not show that a computer can connect.

### 5 V supply

**Measured: nothing.** No voltmeter or USB tester has been used.

**Observed in device mode:** a mouse on the port does not light up, and a phone does not charge. The
mouse worked on this port in host mode. Both observations fit a port without 5 V. They do not give a
voltage, and they do not cover the time during a start.

**Source code:** the realme driver has no visible way to turn the supply off on this board. There is no
`pwrctl_pin` in the stock device tree, no `VBUS_SWITCH_GPIO`, and `VBUS_OFF` is cleared for host mode but
never set for device mode. If the port really is off, the stock firmware does it somewhere else.

The realme device controller driver does not use a 5 V signal from the computer to start a connection
(`vbus_session` is commented out). So a cable without the 5 V line may be enough. This is not tested.

### Still open

- What is the voltage on the port in both modes, and during a start?
- Does a computer see the projector on this port?
- Does device mode also work in the bootloader?
