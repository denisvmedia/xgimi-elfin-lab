# Updating the Elfin to Android 11 (firmware 3.x)

This is a read-only analysis of whether the XGIMI Elfin XL03A can move from its 2.6.139 (Android 10)
firmware to the 3.x (Android 11) branch. **Nothing was flashed.** The conclusion is that it looks
feasible and appears to be the designed path, but there are real risks and it is not proven safe end
to end. Do not flash on the strength of this document alone.

## The short version

- XGIMI ships **one multi-model firmware** for the whole platform (codename `kenai`, SoC M7632 /
  MT9612). A single `.bin` carries the profiles for the Elfin, HORIZON, HORIZON Pro, Aura, Halo and
  more, and each unit selects its own profile at runtime.
- The USB-upgrade installer is gated by a **model check in the bootloader**
  (`Xgimi_MultiModel_Check`), which reads the unit's stored model name and verifies the package
  supports it. The package declares support by carrying that model's profile.
- The Android 11 package **3.22.314** (build 2024-12-26) carries a full, updated **Elfin profile
  (`F131`)**, so an Elfin should pass the check and install it. The unit keeps its identity because
  the per-device `eeprom` partition is not overwritten.

## What was checked, and how

The 2022 `2.6.139` images were analyzed from the local copies. The Android 11 `3.22.314` image was
read **by HTTP byte ranges** from XGIMI's CDN, without downloading the whole 3.7 GB file:

`https://product-library.static.xgimi.com/firmware/release/MTK9629/horizonpro/MTK9629_AIOLIA_R_OSV_3.22.314_20241226-184425/XGIMI_XGIMIGALILEO_XK03H.bin`

(The file is named for the HORIZON Pro `XK03H`, but its content is the shared multi-model build.)

### Multi-model packaging (confirmed)

- The local Elfin `2.6.139` image contains markers for every platform sibling: `AG222` (HORIZON),
  `XK03K`, HORIZON Pro, `XGIMI AURA`, `XGIMI Halo`, `AF111`, and all `atv_kenai_*` model codes, plus
  each model's OEM key (`ATV00100021{ZL01,AM01,AM02,PS02,YH01,YM01}`). `ZL01` is the Elfin (WWZL01).
- The three `2.6.139` packages (Elfin, HORIZON, HORIZON Pro) share byte-identical `boot.img`
  (`bd86e5a9…`), `dtb.img` (`d2003b5b…`) and `xgimiconfig.img` (owner-reported SHA-256 match). So the
  per-model difference is not in boot/system; it is selected at runtime.

### The install script (both versions)

The USB-upgrade script in the `.bin` header is a flat partition rewrite, titled `# Device : kenai`,
with **no model gate**: `mmc create …` for every partition, then `filepartload` + `mmc write.p`.
Key points for 3.22.314:

- `eeprom_a` is **created but never written** — the per-device identity (model name) is preserved.
- `factory_a` **is** erased and rewritten from the package.
- `userdata` is recreated (a full data wipe).
- Partition layout matches 2.6.139; offsets shifted because MBOOT grew (0x462fb7 → 0x4bf9b7).

### The real gate is in the bootloader (confirmed)

The model check is not in the script; it is in MBOOT. Both the 2.6.139 and the 3.22.314 MBOOT
(3.22.314 MBOOT SHA-256 `683651573c…`) contain:

- `Xgimi_check_usb_update_modelname`, `Xgimi_MultiModel_Check` → on failure
  `fail : Xgimi_MultiModel_Check-----> not valid` → `refused`.
- `USB Upgrade XgimiModelName:%s` (reads the unit's model, `F131` for the Elfin).
- `MCU : mcu model is Matching , update continue`.

MBOOT has **no hardcoded model list**. The set of supported models is declared by the package (the
profiles it carries), which is exactly why one file serves many models. So the proof that an Elfin is
accepted is that the package carries the `F131` profile — not a line of bootloader code.

### The Elfin profile is in the Android 11 package (confirmed)

From the `3.22.314` `xgimiconfig` partition (read by byte range), the `F131` profile is present and
is the Elfin:

```ini
ProductName       = "atv_kenai_wwzl01"
DeviceShowName    = "XGIMI Elfin"
BluetoothDeviceName = "XGIMI Elfin"
```

The package declares support for `XGIMI Elfin`, `AURA`, `AURA PRO`, `Halo+`, `NEW Halo`, `HORIZON`,
`HORIZON PRO`, and `HORIZON Ultra`. The owner's deeper comparison found 99 of 111 `F131` config files
identical to 2.6.139; the 12 that changed cover DLP/brightness, autofocus selection, audio, HDMI
EDID, the boot logo and system config — i.e., XGIMI updated the Elfin profile for Android 11. The
`3.x` branch also adds an app `com.xgimi.upgrade` that is absent in 2.6.139.

## Version jump

| | Elfin now | 3.22.314 | latest OTA (reported) |
|---|---|---|---|
| Version | 2.6.139 | 3.22.314 | 3.24.327 |
| Android | 10 (API 29) | 11 (API 30) | 11 |
| Kernel | 4.19.79+ | 4.19.195+ | 4.19.195 |
| Security patch | 2022-09 | 2024-11 | 2026-05 |

The `3.24.327` figures come from owner reports; that image was not obtained. `3.22.314` is the newest
image actually analyzed.

## Why this is not a green light

- **MBOOT is rewritten** (a bootloader update). Secure boot must accept the new MBOOT. The package is
  XGIMI-signed with platform keys and should pass, but a failed MBOOT write is a hard brick.
- **`Xgimi_MultiModel_Check` was not traced instruction by instruction.** The content-based argument
  (F131 profile present, same mechanism that already serves the Elfin at 2.6.139) is strong but is
  inference, not a line-level proof.
- **`factory_a` is rewritten.** If any per-unit calibration lives only there (and not in the
  preserved `eeprom`), it could be lost. XGIMI's own updates do this, so it is probably model-generic,
  but it is a risk.
- **The file is named for the HORIZON Pro.** No Elfin-named (`XGIMI_XGIMIGALILEO_XL03A.bin`) 3.x
  image was located. The content is multi-model, but XGIMI officially warns against cross-model files.
- **`userdata` is wiped**, and a later downgrade to 2.6.139 may be blocked by a version/rollback check
  (`incompatible version` is present in MBOOT).
- Recovery from a bad flash means re-running the stock 2.6.139 Elfin `.bin` over the same USB upgrade,
  which only works if MBOOT still boots.

## Open items

1. Find an Elfin-named 3.22.314 / 3.24.327 image (truly official for XL03A), or get XGIMI to confirm.
2. Confirm the 3.x MBOOT's secure-boot acceptance on this unit (same keys across the platform?).
3. Confirm nothing unit-critical lives only in `factory_a`.
4. Whether a normal OTA path from 2.6.139 to 3.x is offered for the Elfin at all (Google GMS handles
   the OTA; XGIMI may simply not have published it for the Elfin's OEM key).
