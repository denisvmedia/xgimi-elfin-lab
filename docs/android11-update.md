# Updating the Elfin to Android 11 (firmware 3.x)

This is a read-only analysis of whether the XGIMI Elfin XL03A can move from its 2.6.139 (Android 10)
firmware to the 3.x (Android 11) branch. **Nothing was flashed.** The conclusion is that it looks
feasible and appears to be the designed path, but there are real risks and it is not proven safe end
to end. Do not flash on the strength of this document alone.

## The short version

- XGIMI ships **one multi-model firmware** for the whole platform (codename `kenai`, SoC M7632 /
  MT9612). A single `.bin` carries the profiles for the Elfin, HORIZON, HORIZON Pro, Aura, Halo and
  more, and each unit selects its own profile at runtime.
- The single-`.bin` USB upgrade has **no model-admission check that reads the package's profile list**
  (an earlier version of this page got that wrong; see the correction below). The installer rewrites
  the partitions from the `.bin` regardless of model.
- The Android 11 package **3.22.314** (build 2024-12-26) carries a full, updated **Elfin profile
  (`F131`)**, which matters for the *runtime* configuration the unit picks after boot. The unit keeps
  its identity because the per-device `eeprom` partition is not overwritten.
- A separate low-level comparison of the two packages found **no obvious hardware incompatibility**
  with the Elfin in the early boot, DDR and eMMC init, but it is not a safety guarantee.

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

### Correction: how the model check really works

An earlier version of this page claimed that `Xgimi_MultiModel_Check` reads the unit's model and
validates it against the profiles the package carries, so an Elfin "passes because the `F131` profile
is present." A disassembly of both MBOOTs shows that is **wrong**:

- Both MBOOTs (3.22.314 MBOOT SHA-256 `683651573c…`) contain `Xgimi_check_usb_update_modelname`,
  `Xgimi_MultiModel_Check`, and the debug strings `MultiModel[%d][%s]` and
  `pModelName:%s[%d] pMultiModel[%s]`. The check compares the device's model name against an env
  value, `xgimi_multi_model` — **not** against the profile directories inside the `.bin`.
- The `Xgimi_check_usb_update_modelname` handler first looks for a **separate service INI on the USB
  stick**. For a plain single-`.bin` install (no service INI), the `Xgimi_MultiModel_Check` branch is
  **not taken** at all. So the ordinary USB upgrade has no model-admission gate that would refuse a
  package based on model.
- The `MCU : mcu model is Matching` string is about the microcontroller, and the Elfin's `F131`
  profile sets `mcuType=4` (`EN_NONE_MCU_TYPE`, no MCU). It says nothing about admitting the package.

So nothing in the bootloader refuses the package on model grounds for a normal single-`.bin` install.
That makes the install *more* likely to proceed, but it also means safety does **not** rest on a
model check — it rests on the package genuinely being multi-model and the hardware actually matching.
That is what the low-level comparison below is for.

### Low-level compatibility (no obvious blocker, not a guarantee)

A separate static comparison of the 2.6.139 and 3.22.314 packages (reproducible with
`elfin_boot_compare.py`, stdlib only) found:

- **Early boot (pre-MBOOT).** The USB script writes a 216 KiB early payload to the eMMC boot area
  before MBOOT. That payload is **byte-identical** across Elfin 2.4.122/2.5.128/2.6.139,
  HORIZON 2.6.139 and HORIZON Pro 2.6.139 — strong evidence of one shared hardware platform. In
  3.22.314 it changed (newer), with the differences below.
- **DRAM/MIU tables.** 34 of 38 tables are byte-identical; the four shared tables each flip **one bit**
  in one entry (`C8 → 48`), and a new hardware selector code `0x5C` adds four tables. The meaning of
  that bit could not be established — an **unresolved risk** for the specific DRAM on the Elfin board.
- **eMMC init.** Near-identical; only PC-relative literal relocations differ.
- **Optics.** `F131` keeps `DlpType=4` → the TI3437 driver, present and used in both MBOOTs; DLP
  ready/power GPIO indices unchanged (PWM brightness params changed).
- **Board.** `tvconfig` matches 358/370 files including `Board.h`, `Customer_1.ini`, `PM.bin`; RTPM
  is byte-identical. `board.ini` bumps software I2C buses 3 → 5 and remaps one GPIO pad (role on the
  XL03A unknown). `armfw` changed (equivalence not established); the DTB adds a 100 MiB IOMMU region.
- **`factory_a`.** In **both** distributed packages it holds only `/bin/factory_clt` and
  `/bin/factory_svc` — no calibration files. So comparing the two images does not settle whether a
  live unit's per-unit calibration (if any, written after production) survives the rewrite.

### The Elfin profile is in the Android 11 package (confirmed)

From the `3.22.314` `xgimiconfig` partition (read by byte range), the `F131` profile is present and
is the Elfin:

```ini
ProductName       = "atv_kenai_wwzl01"
DeviceShowName    = "XGIMI Elfin"
BluetoothDeviceName = "XGIMI Elfin"
```

The package declares support for `XGIMI Elfin`, `AURA`, `AURA PRO`, `Halo+`, `NEW Halo`, `HORIZON`,
`HORIZON PRO`, and `HORIZON Ultra`. The `F131` profile has 111 files; **99 are byte-identical** to
2.6.139 and **12 changed** (none added or removed). Extracted from both full images and diffed, the
12 are:

| File | 2.6.139 → 3.22.314 | What it is |
|---|---|---|
| `dlp/dlp.ini` | 4459 → 6176 B | DLP / brightness |
| `xlab/Autofocus.ini` | 6853 → 8341 B | autofocus |
| `audio/aq/sound.ini` | 5408 → 5998 B | audio tuning |
| `tv/edid14_1..3.bin`, `tv/edid20_1..3.bin` | 256 → 256 B each | HDMI EDID (6 files) |
| `logo/boot0.jpg` | 45346 → 69694 B | boot logo |
| `env/CustomerEnvTbl.xml` | 5226 → 5393 B | customer env |
| `system.ini` | 3823 → 3990 B | system config (e.g. `mcu_bus_type`) |

So XGIMI did update the Elfin profile for Android 11. The `3.x` branch also adds an app
`com.xgimi.upgrade` that is absent in 2.6.139.

## Version jump

| | Elfin now | 3.22.314 | latest OTA (reported) |
|---|---|---|---|
| Version | 2.6.139 | 3.22.314 | 3.24.327 |
| Android | 10 (API 29) | 11 (API 30) | 11 |
| Kernel | 4.19.79+ | 4.19.195+ | 4.19.195 |
| Security patch | 2022-09 | 2024-11 | 2026-05 |

The `3.24.327` figures come from owner reports; that image was not obtained. `3.22.314` is the newest
image actually analyzed. Its kernel is `Linux version 4.19.195+ … #1 SMP PREEMPT Thu Dec 26 20:02:32
HKT 2024`.

### Independently reproduced

The full `3.22.314` image was downloaded (SHA-256
`60afa45761ca7c1667c9673595e694f3d715009530714c7800e2903781298c67`) and the above was reproduced from
it, not just read over the wire: the early-payload and MBOOT hashes match, the DRAM/eMMC comparison
script prints the same tables and the single `C8 → 48` bit change, `factory_a` in both images holds
only `factory_clt`/`factory_svc`, and the `F131` 111-file diff is as tabled above.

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
