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
**Yes, it looks enforced.** An earlier draft here guessed that `setenv verify n` might make
`verifiedbootstate=green` cosmetic and let a Magisk-patched boot.img run without unlocking. The
firmware evidence now points the other way:

- The running kernel cmdline has **`SECURITY=ON`**, the MStar secure-boot switch. (An earlier draft
  also said `efuse` was in the cmdline. That was a false grep match against `REFUSED` in a logcat
  line; `efuse` is **not** in the cmdline. Corrected.)
- MBOOT contains secure-boot / RSA code, seen as strings: `authenticate android's boot and recover
  image`, `authenticate the kernel image`, `Error: RSA Authentication Fail!!`, `Hash check failed.`,
  `Customer KeyBank is valid`, `AES ... by Efuse key`, `MDrv_SYS_GetEfuseDid`. Build path
  `.../bootable/bootloader/mboot-mtk/mboot` (MT9612). These strings show the machinery exists; they
  do **not** prove it is provisioned and enforced on this unit, or that the boot-image RSA key lives
  in eFuse.
- `setenv verify n` is the legacy U-Boot image CRC flag, separate from this RSA authentication, so
  it does not by itself turn secure boot off.

So a modified boot image may well fail authentication and not boot, but that is **not proven**: the
condition that gates `authenticate`, and whether it runs for the normal boot path, were not traced.
The weight of evidence leans against a simple Magisk-patched-boot route on this locked unit, but it
is a lean, not a certainty. No Elfin-specific report of such a root was found either way.

### 3. Is a repacked firmware `.bin` accepted over the USB upgrade?
**Partly answered.** The USB upgrade checks a `Full Usb Upgrade Bin CRC_value`, and a repacked image
would still face secure-boot (RSA) on the signed partitions. There is a bootloader model routine
(`Xgimi_MultiModel_Check`), but a disassembly shows it compares the unit's model to an env value and
is **not** invoked on a plain single-`.bin` install, so it is not a model-admission gate for the
normal USB upgrade. The official packages are **multi-model** (one `.bin` for the whole `kenai`
platform, carrying every model's profile), which is how one file serves the Elfin, HORIZON, HORIZON
Pro and the rest. See [android11-update.md](android11-update.md) for the full analysis, including the
finding that the Android 11 `3.22.314` package carries a complete Elfin (`F131`) profile and that a
low-level comparison found no obvious hardware blocker.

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

## Other service transports

This section is a static read of the official 2.6.139 package and the running Android. All offsets
below are inside the `MBOOT` payload. In our local copy the payload starts at `0x36000`, after an
eMMC boot area; its SHA-256 is `96d642f4cfabebdf55ca3008afac073cb400ce41782b66b9f0fce0bff846f30c`.
[`tools/verify_mboot.py`](../tools/verify_mboot.py) checks the hash and every offset below.

### MBOOT fastboot transports (static)

Verified by reading the bytes at these offsets:

- `mstar_usb` at `0x3AA8EB`, `boot-bootloader` at `0x33BEC9`, `Enter into the fastboot mode` at
  `0x3DA787`. The normal `boot-bootloader` path selects the USB transport.
- A separate **UDP fastboot** path exists. `fastboot_port` defaults to **5554** (a `u32` at
  `0x3EE9A0`). No way to select it from Android has been found, so treat network fastboot as
  present in the bootloader but not reachable by a confirmed step.
- The USB fastboot gadget descriptor at `0x43F534` is VID:PID `0bb4:0fff` (an Android/HTC-style
  fastboot id). This is the expected VID:PID during fastboot enumeration, not yet verified on hardware.

### USB-Ethernet whitelist in MBOOT

The bootloader's USB-Ethernet driver accepts only five old USB 2.0 10/100 chips. The table is five
8-byte entries at `0x43F50C`:

| VID:PID | Chip |
|---|---|
| `0bda:8150` | Realtek RTL8150 |
| `07a6:8515` | ADMtek ADM8515 "Pegasus II" |
| `0b95:772a` | ASIX AX88772A |
| `0b95:772b` | ASIX AX88772B / AX88772C (revisions differ by `bcdDevice`) |
| `0b95:7720` | ASIX AX88772 |

None of the adapters on hand match: the RTL8153 (`0bda:8153`) and RTL8156 (`0bda:8156`) USB adapters,
and the hub's own RTL8152 (`0bda:8152`), are all newer Realtek parts. So a network-fastboot attempt
over Ethernet would need one of the five chips above (an ASIX AX88772 is the easiest to buy), and even
then it is unproven that MBOOT brings up the link and starts the UDP listener.

### UART

Correction to an earlier note: the running system uses **`ttyS0`**, not `ttyS2`.

- Android runtime: `ro.boot.console=ttyS0`, and the logcat boot line shows `console=ttyS0,115200`.
- The official install script and both device trees (boot and recovery) set
  `console=ttyS0,115200`. The device tree's default bootargs also carry `ip=dhcp`, but the
  bootloader replaces the cmdline: the running Android `/proc/cmdline` has `console=ttyS0,115200`
  and no `ip=dhcp` (see the recovery note below).
- `ttyS2,115200n8` appears only as a compiled-in string inside MBOOT. Which physical UART the
  bootloader itself drives is not established.

The signal level is **not measured**. It could be 3.3 V or 1.8 V. Measure before connecting an
adapter. UART is the most promising service path. Opening the case and finding the pads is one way
in (board photos are in the FCC filing, see below), but there may be a way that needs no opening:
see UART over HDMI next.

### UART over HDMI (`uart2hdmi`)

The bootloader can route its console UART onto an HDMI connector. These strings are in our MBOOT at
`0x40FFC5`:

- `uart2hdmi`, `Switching UART to HDMI!!!`, `Switching UART to console!!!`.
- The switch is driven by flags that `console_init_r` reads: `force_hdmidebug`, `xgimi_hdmidebug`,
  `hdmidebug`, `UARTOnOff`/`uartOnOff`, `forceDbg`, `hdmiDbg`. The string `setenv UARTOnOff on` is
  also present.

So the bootloader has a built-in "console on HDMI" mode. This matters because it could give access to
the bootloader prompt **without opening the case**.

A Chinese forum ([touying.com](https://www.touying.com/archiver/tid-50254.html)) documents the same
thing on the sister model XGIMI H3 (2022):

- Turn it on in a menu: System Info page, long-press the remote's down key to reach factory test
  mode, set **"UART to HDMI" = ON**. (Not confirmed to exist in this exact form on the Elfin
  2.6.139 menu; the post notes XGIMI changed these menus between firmware versions.)
- Hardware: a USB-serial adapter (CH340/CH341) in serial mode, plus a home-made HDMI plug breakout
  and wires. Cross TX and RX: projector HDMI `GND -> GND`, HDMI `TXD -> adapter RXD`,
  HDMI `RXD -> adapter TXD`.
- Use the HDMI port closest to the USB port.
- In a serial terminal press Ctrl+C to get the debug prompt. Baud is almost certainly 115200
  (`console=ttyS2,115200n8` in MBOOT).

Not established for the Elfin: which HDMI pins carry TX/RX/GND, the signal voltage (3.3 V or 1.8 V,
so a 5 V CH340 could damage it), and whether the menu toggle is in the same place. The exact pinout
and level must be checked before wiring anything. The H3 post uses the DDC/I2C pins: HDMI pin 15
(SCL) as RX, pin 16 (SDA) as TX, pin 17 as GND, pin 18 (+5 V) left unconnected. Unconfirmed on the
Elfin.

**The toggle is not in this model's factory menu.** Checked in the factory app on the unit
(`com.xgimi.minitvfactory`, version 2.0.0.35, code 20220705):

- The "HDMI Debug" item is built in code by `SecondMenuActivity.addHdmiDebugItem()`, which calls the
  MediaTek factory HAL (`set_uart_pipe_mode`, `set_factory_uart_onoff`) and a GPIO mux
  (`GENERIC_GPIO_HDMI_DEBUG`), and persists `xgimi_hdmidebug`.
- The factory menu for this model (`atv_kenai_wwzl01`, F131) is JSON-driven
  (`assets/config/mtk9612/atv_kenai_wwzl01.json`): 63 items across 2 pages. None is HDMI Debug or
  UART. No item navigates to `SecondMenuActivity`.
- `MainFactoryMenuActivity` is the only exported entry (actions `android.intent.action.MAIN` and
  `com.xgimi.action.factoryMenu`); it opens the JSON menu. `SecondMenuActivity` is not exported and
  has no intent filter, so it is not launchable from outside the app, and nothing in this model's
  flow reaches it.
- The current HDMI-Debug state is not readable from an adb `shell` (no property, `getHdmiDebug` goes
  through the system factory service). The MBOOT default for `xgimi_hdmidebug` is `false`.

So the hardware path exists, but on this unit there is no stock-UI route to switch it on. Decompiling
the app with jadx settles it:

- `SecondMenuActivity` is referenced by no other class. Nothing in the app starts it, and it is not
  exported, so it cannot be reached from the stock UI or by an adb `am start` from `shell`.
- The only exported entry, `MainFactoryMenuActivity` (action `com.xgimi.action.factoryMenu`), starts
  `MainFragmentActivity`, which is the JSON menu without HDMI Debug.

So `addHdmiDebugItem()` never runs on this build. Turning HDMI Debug on would need the MediaTek
factory service or writing the bootloader flag directly — both need system or root access.

Two more notes from the decompiled handler, which match a separate native-library analysis:

- Turning HDMI Debug **on** sets both the HDMI-debug flag and `UARTOnOff=on`
  (`setHdmiDebugState(true)` then `setUartOnOff("on")`). Turning it **off** calls only
  `setHdmiDebugState(false)` and never `setUartOnOff("off")`, so the UART enable is **not** cleared.
  The toggle is not cleanly reversible from the app.
- The model gate is in the bootloader, not the app: `MBOOT` has `Xgimi_CheckHdmiDbg`, which reads
  `xgimi_hdmidebug`, `force_hdmidebug` and `XgimiModelName`, prints `hdmiDbg is open/close`, and runs
  just before `fan_control 1`. It has a special branch for model `AF111`; this unit is `F131`, which
  takes the other branch. Whether the `F131` branch actually routes the UART onto HDMI pins is not
  traced yet.

The native side checks out: `libxgimi.so` (SHA-256 `a10bc349…`) exports both `HDMIDebugEnable` and
`EnableUart` as separate operations, with `Msrv_DataBase_Manage_Mtk` doing `setEnv`/`saveEnv`. The
service `gmpf_main` lives at `/vendor/bin/gmpf_main` (running, per `init.svc.gmpf_main`); `shell`
cannot read it (permission denied), so it has to be pulled from the firmware image, not the device.

### The mux register is known; the board pinout is not

**Confirmed: which register routes UART to HDMI.** It is documented in TCL's open MStar source
(`TCLOpenSource/mt9221`, which is in this project's build tree as `src/tcl-mt9221`). In
`drivers/misc/mtk_uart_misc.c`, `hdmi_to_uart_sysfs_store()` writes the `PM_MISC` block:

```c
#define PM_MISC_RIU        (RIU_VIRT_BASE + 0x5C00)   // RIU_VIRT_BASE = 0xFD000000
#define PM_MISC_DBG_OW     (0x1E)
#define PM_MISC_DBG_OW_EN  (0x1)
#define PM_MISC_DBG_OW_VAL (0x10)
// enable:  PM_MISC[0x1E] = PM_MISC_DBG_OW_EN | PM_MISC_DBG_OW_VAL
```

A separate disassembly of `Xgimi_CheckHdmiDbg` in our MBOOT matched this: same RIU base, same
`PM_MISC` block and offset, same two bits. So the bootloader's `F131` branch writes this exact
register to switch the console UART onto HDMI. The register's purpose is now independently
established.

**Not in the Android kernel.** The factory `boot.img`/`recovery.img` kernels have only the `PM_SLP`
pad controls (`uart_rx_enable`, `uart_tx_enable`); they do **not** compile `hdmi_to_uart` or the
`PM_MISC` block (the realme source stops before it). So there is no Android-side `hdmi2uart` sysfs on
the Elfin — the switch is bootloader-only.

**Still unknown: the physical pins on the XL03A board, and the logic level.** The register flips an
internal mux; where that lands on the HDMI connector is a board-schematic question, not in the
register. Cautions:

- The H3 forum pinout (HDMI 15/16/17) is for a **different chip** (H3 is m7221, the Elfin is m7632),
  so it does not transfer.
- MStar GPIO id 358 does not map cleanly to a pin in the m7632 GPIO table.
- Some MStar boards leave the UART-to-HDMI link unpopulated even though the silicon supports it, so
  the retail XL03A may not route it at all.

Resolving the pins needs the XL03A schematic, XGIMI, or probing with the mode enabled — and enabling
it needs root. With the mode off, pins 15/16 carry normal DDC/I2C.

### Recovery: network parts are present, but nothing turns them on

Correction to an earlier note that said recovery had "no network stack." That was wrong. From the
recovery image (SHA-256 `62d6c593b…`), kernel config read out of `IKCONFIG`:

- `CONFIG_NET=y`, `CONFIG_INET=y`, `CONFIG_IPV6=y`, `CONFIG_PACKET=y`.
- USB-Ethernet drivers built in: `CONFIG_USB_USBNET=y`, `CONFIG_USB_RTL8152=y` (covers RTL8152/8153),
  `CONFIG_USB_NET_AX8817X=y`. Wi-Fi stack present as modules: `CONFIG_CFG80211=m`, `CONFIG_MAC80211=m`.
- `CONFIG_IP_PNP is not set`, so the `ip=dhcp` in the device tree's default bootargs does nothing
  on its own (and it is not in the running cmdline anyway).

The recovery ramdisk also has network tools as toybox links: `ifconfig`, `netstat`, `nc`, `netcat`,
`microcom`, plus `insmod`/`modprobe`.

What is still **not** there is anything that brings a network up by itself:

- No interface config, DHCP client, or `wpa_supplicant` step in `init.rc` / `init.recovery.m7632.rc`.
- `adbd` and `fastbootd` are both `disabled`, and `adbd` only auto-starts under
  `on fs && property:ro.debuggable=1`. The build has `ro.debuggable=0`, so it does not start.
- `service.adb.tcp.port=5555` and `persist.adb.tcp.port=5555` are present but inert without adbd.
- The only adbd/fastbootd transport wired here is USB (FunctionFS, `/dev/usb-ffs/fastboot`).

So recovery has the drivers, the IP stack and the tools, but no automatic network and no network adb.
Using any of it would need a shell inside recovery first, which is the missing piece. Do not write
recovery off; there is no confirmed way in over the network yet.

### SoC naming

Three names refer to the same chip and can coexist:

- **MT9629** — the physical die marking. Confirmed from the FCC internal photos: the main SoC reads
  `MEDIATEK MT9629J/AATAB ... ARM`.
- **M7632** — the platform name in the kernel config and `init.recovery.m7632.rc`.
- **MT9612** — the tag in XGIMI's build paths.

T31 is MediaTek's product family for this line, so it is not ruled out.

Other chips visible in the internal photos: a Xilinx Zynq `XC7Z020` (ARM + FPGA, likely frame-rate
conversion), the TI DLP set (`DLPA3000` power management marked `11A0381G4`, DLPC controllers), a
MediaTek Wi-Fi/BT module (consistent with the `MT7668` seen on the USB bus), and Samsung DRAM next to
the SoC. The board has an `I2C_DEBUG` pad group near the DLP power chip, which is an I2C bus, not the
UART console. No header with readable `TX`/`RX` labels is visible at the resolution of these photos.

### FCC filing (board photos)

The internal photos and even a schematics exhibit are listed for FCC ID **2AFENXL03A**. `fccid.io`
serves the listing but blocks automated file downloads, so open these in a browser:

- Internal photos: <https://fccid.io/2AFENXL03A/Internal-Photos/Internal-Photos-5377897>
- External photos: <https://fccid.io/2AFENXL03A/External-Photos/External-Photos-5377896>

The schematics and block-diagram exhibits are listed without a download link, which usually means
they are under a confidentiality request.

### FCC test reports: a laptop drove the projector over USB

The FCC radio test reports (STS2105036W07 and STS2105036W09, FCC Part 15.247, May–June 2021) show
the lab wiring. In the "block diagram of the system tested", for both the radiated and the conducted
setup, the chain is:

```
AC plug -> power adapter -> EUT (projector) --C-2--> E-2 notebook
```

The support-units table names the parts:

- **E-2 notebook: Lenovo ThinkPad E470.**
- **C-2: a USB cable, 150 cm.** No ferrite core is noted for it.
- Control software: **`QATool_Dbg`**, "provided by the customer … used to control the operating
  channel as well as the output power level". This is XGIMI's factory QA/debug tool.

So a standard laptop drove the projector over a 1.5 m USB cable, using a vendor debug tool, to steer
the Wi-Fi channel and power during the test. This is a documented, known-good way to attach a host to
the projector over USB without opening the case.

What the report does **not** say is the USB protocol on that cable. A laptop controlling the
projector points to the projector acting as a USB **device** (the `QATool_Dbg` link is most likely
adb or a serial debug channel), which lines up with the device mode this project is chasing and with
a direct port-to-port cable. The text alone does not prove device mode, and it does not give the
cable type (A-to-A, or an adapter). The actual connection photos are in a separate "Test Setup
Photos" exhibit, not in these reports; that exhibit would show the cable in the projector's port.

Correcting an earlier guess: the laptop was driving the projector, so this is not a plain host-mode
test of the USB-A port. It is the opposite direction, and a useful lead.

The "Test Setup Photos" exhibit shows a cable running from the projector's I/O area to the Lenovo
laptop, matching the 150 cm USB cable in the support-units table. Partway along the table there is a
small object with a bright point and a dark rectangular body. An earlier draft called this a metal
USB coupler; that was over-read. At this resolution it could equally be an active adapter with an LED
(for example a USB-serial adapter). The following are **not** proven from the photos or the report:

- that the cable used the external USB-A port (it could be another connector),
- the cable type (A-to-A, or through an adapter),
- that the projector was in USB device mode, or that the link was adb.

What is solid: a laptop was connected to the projector by cable and drove it with `QATool_Dbg`. That
a host can talk to the projector over some wired port in this direction is a useful lead, but the
transport and the port are still open questions.
