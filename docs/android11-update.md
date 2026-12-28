# Updating the Elfin to Android 11 (firmware 3.x)

This analyzes whether the XGIMI Elfin XL03A can move from its 2.6.139 (Android 10) firmware to the 3.x
(Android 11) branch — and then it was done. On 2026-12-28 the unit was flashed with the multi-model
3.22.314 package and **it worked**: the projector boots Android 11, keeps its Elfin identity, and its
autofocus calibration is unchanged. The analysis below was the preparation; the
"[Outcome](#outcome--flashed-and-verified-on-the-unit-2026-12-28)" section records what actually
happened. The design-level conclusion held up end to end, but note this is a cross-model package that
XGIMI does not officially support — it is not risk-free, and a bad flash can brick the unit.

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

## Outcome — flashed and verified on the unit (2026-12-28)

The owner flashed the unit and it succeeded. Method: the 3.22.314 package was written to a FAT32 USB
stick **renamed to `XGIMI_XGIMIGALILEO_XL03A.bin`** (the `UpdateBinName` the Elfin bootloader looks
for), then the forced USB upgrade (hold the power button at boot). The install ran, `userdata` was
wiped, and the projector booted Android 11.

Verified live over ADB after the update:

| Property | Before (2.6.139) | After |
|---|---|---|
| `ro.build.display.id` | `QX.2.6.139` | **`RT.3.22.314`** |
| `ro.build.version.release` | 10 | **11** (SDK 30) |
| `ro.build.version.security_patch` | 2022-09-05 | **2024-11-01** |
| kernel | 4.19.79+ | **4.19.195+** |
| `com.xgimi.upgrade` app | absent | **present** |
| `ro.boot.xgimi.modelname` | F131 | **F131** (unchanged) |
| `ro.oem.key1` | ATV00100021ZL01 | **ATV00100021ZL01** (unchanged) |
| `ro.product.model` | XK03H | XK03H (unchanged — package base name) |

So MBOOT/secure-boot **accepted** the package, DDR trained, the device boots, and the **Elfin identity
is preserved** (`F131` + `ZL01` OEM key) even though the package is nominally the HORIZON Pro's.

**The autofocus calibration survived.** The 11 autofocus coefficients read from the live log
after the update are identical to the pre-update backup:

```
109.779999  104.620003  566.520020  107.830002  591.190002  368.269989
90.589996   368.679993  100.000000  8.000000    504.000000
```

This matches what the `@xgimi_skip` policy predicts. Only autofocus was compared. The other factory
values (auto-keystone, ToF, optics, white balance) have the same policy, but they cannot be read
without root, so their survival is expected and not measured.

**Correction:** an earlier version of this page said that the `m_prjKeyStonePt` corners in the log show
that the geometry calibration loads normally. They do not. They are the result of the last automatic
keystone run, the same numbers as `actual_result` in the `ATVAutoKeystone` event.

Notes from the live run:
- `userdata` is wiped, so ADB network debugging resets to off and must be re-enabled. The IP address
  can change. Re-authorize ADB on the new boot (check "always allow").
- The stock 2.6.139 image (`72ae2e7d…`, matching this unit's vbmeta digest) was on the same stick under
  another name, so a rollback would have needed a computer to rename the files first. It was **not
  needed**, and the 3.22.314 → 2.6.139 downgrade remains untested.

### After the update: Google Play crashes until it updates itself

The firmware ships Google Play 42.8.19 (September 2024). On this unit it froze, crashed with
`NoSuchElementException: Key …TvMainActivity@… is missing in the map`, and then crashed on every start.
Clearing its data helped only for a short time.

Play was already downloading its own update to 54.8.13. The old version used so much memory that the
system killed it before the update finished (`lowmemorykiller: … swap is low`). The projector has
1.7 GB of RAM. This order worked:

1. Close the other apps, so that more memory is free.
2. Clear the data of Google Play and open it.
3. Leave it on the screen, even if it freezes. Here the update was ready after about one minute. The
   log then says `Self-update ready to be installed, waiting for market to close`.
4. Press Home. The update installs a few seconds later.

After that Play opened twice without a crash, the second time after a forced stop. Removing the Play
updates or flashing again brings the old version back.

### Restoring apps and data

- 14 of 15 saved apps installed again with `adb install`. Google blocked the old SmartTube package
  (`com.teamsmart.videomanager.tv`), whose signing key was compromised in 2025. Its replacement
  `org.smarttube.stable` installed normally.
- `adb backup` on Android 10 followed by `adb restore` on Android 11 worked for VLC and one more app.
- The restore dialog waits 60 seconds. `adb restore` returns 0 even when nothing was restored, so check
  the log for `Full restore pass complete`. An expired dialog stays open and hides the next request:
  close it with Back before trying again.

### Automatic keystone

The owner found automatic keystone unreliable before the update too. After the update, one run
succeeded and three runs failed with `ERROR_USR_POINT` and left the picture uncorrected. At least the
first of these failures happened around the time the screensaver was on. The cause is unknown.

Each `ATVAutoKeystone` event in the log also holds `gyro_data`. Its length is about 4096 units, which
fits the gravity vector of an accelerometer, so the tilt of the projector can be calculated from it
without root. Which axis is roll, and the zero offset, are not calibrated yet.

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
  in one entry (`C8 → 48`), and a new hardware selector code `0x5C` (Winbond, 2 GiB) adds four tables.
  That bit is now **identified**: it is bit 15 of the MIU DTOP register at RIU `0x101230` / `0x100630`,
  named `reg_rw_switch_en` in the public MStar M7632 bootloader source (read/write switch of the
  memory controller). It is **not** a voltage, clock or size selector. The change is stock platform
  code, not an Elfin-specific tweak: see the DDR cross-check below. This removes it as a distinct risk,
  though static tracing still does not prove the memory training physically passes on the Elfin's RAM.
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

### DDR init matches public MStar source (confirmed)

A separate static ARM trace of the early payloads in both images (reproducible with
`elfin_ddr_path.py`, stdlib only) was run against the public MStar M7632 bootloader headers from
`Amazon-OSS-Kernels/android_kernel_mstar_t31` (all eight header files pinned by SHA-256 and fetched
from two revisions). It confirms:

- **14 of 14 old selector paths** (7 hardware codes × cold-boot/STR-resume) reach the two paired MIU
  stores in both images. `MemTotal = 1840136 KiB` from the Elfin's `arc.zip` is consistent only with
  selectors `0x5A` / `0x58` (2 GiB).
- The `C8 → 48` flip is exactly the `reg_rw_switch_en` bit. In 2.6.139 the DQS code sets the bit back
  after training; in 3.22.314 that restore is removed, matching an `#if 0` block in the public source.
- **Table bytes match the public source exactly**: the earlier revision (no Winbond) is **38/38**
  tables identical to 2.6.139 after normalizing that one bit; the newer revision is **42/42 tables,
  1037/1037 records** identical to 3.22.314, including the four added `0x5C` (Winbond) tables.

So the DDR init in the Android 11 build is unmodified stock MediaTek/MStar platform code; the one bit
that earlier looked unexplained is a deliberate upstream change, independent of the Winbond addition.

### Factory calibration across the update

Per-unit calibration (autofocus, optics, auto-keystone, ToF, white balance, g-sensor) lives in the
`xgimicri` partition (`mmcblk0p3`, 10 MiB, owner `system:drmrpc`), **not** in `factory_a`. The USB
script does not rewrite `xgimicri`, and the 3.22.314 MBOOT's reset policy marks these keys
`@xgimi_skip`, so they are preserved on update rather than reset. This was verified on the real
firmware bytes with `check_policy.py`: 2.6.139 → 107 keys (45 white-balance), 3.22.314 → 207 keys
(85 white-balance), every factory-calibration key `@xgimi_skip`, the old 45 WB keys a subset of the
new 85, and **no key dropped**. User-set geometry/zoom/color-temperature are reset by design.

Reading those values off a live unit for a backup is a different matter and **needs root**. On the
owner's unit (read-only ADB, firmware 2.6.139) the `xgimicri` block, the `XgimiDataBase.db` files and
`trapezoidcorrect_points_offset.ini` are all `permission denied`, and `/system/bin/gmpfUnit`
segfaults on every `get` command. The only factory numbers readable without root are the 11 autofocus
coefficients, which the firmware logs when autofocus runs (captured once:
`109.78, 104.62, 566.52, 107.83, 591.19, 368.27, 90.59, 368.68, 100.0, 8.0, 504.0`). A values backup
is not required for the update to preserve calibration — the MBOOT policy does that — but a full
export/restore of `xgimicri` is not possible without root.

## Risks weighed before the flash (and how they turned out)

This was the pre-flash risk assessment. The flash on 2026-12-28 succeeded (see
[Outcome](#outcome--flashed-and-verified-on-the-unit-2026-12-28)), so the resolved items are marked.

- **MBOOT is rewritten** (a bootloader update). Secure boot must accept the new MBOOT. The package is
  XGIMI-signed with platform keys and should pass, but a failed MBOOT write is a hard brick.
  **→ Resolved: the unit booted, so secure boot accepted the new MBOOT.**
- **`Xgimi_MultiModel_Check` was not traced instruction by instruction.** The content-based argument
  (F131 profile present, same mechanism that already serves the Elfin at 2.6.139) is strong but is
  inference, not a line-level proof. **→ Resolved: the single-`.bin` install proceeded and the unit
  kept its `F131` identity.**
- **`factory_a` is rewritten.** Per-unit calibration lives in the preserved `xgimicri` partition, not
  here (see "Factory calibration across the update"), so this is a smaller risk than it first looked.
  It still matters only if something unit-specific lives *only* in `factory_a`; the distributed images
  hold just `factory_clt`/`factory_svc` there, and a live unit's `factory_a` was not read (needs root).
  **→ No problem seen: the autofocus coefficients are identical and the picture works.**
- **The file is named for the HORIZON Pro.** No Elfin-named (`XGIMI_XGIMIGALILEO_XL03A.bin`) 3.x
  image was located. The content is multi-model, but XGIMI officially warns against cross-model files.
- **`userdata` is wiped** on install. A downgrade back to 2.6.139 is **not** blocked by AVB rollback:
  every vbmeta struct in both images carries `rollback_index = 0` (see "Anti-rollback and recovery"),
  so AVB permits it. One residual unknown is the AVB signing key change between generations and any
  hardware rollback counter, which could not be read.
- Recovery from a bad flash means re-running the stock 2.6.139 Elfin `.bin` over the same USB upgrade,
  which only works if MBOOT still boots. Both `F131` profiles name the same recovery file
  (`UpdateBinName = "XGIMI_XGIMIGALILEO_XL03A.bin"`), and the local 2.6.139 image is confirmed to match
  the unit (see below).

### Correction: `incompatible version` is not a rollback gate

An earlier version of this page cited `incompatible version` in MBOOT as evidence of a downgrade
block. That was **wrong**. In both MBOOTs the string sits at the end of the standard zlib error table
(`need dictionary`, `stream end`, `file error`, `stream error`, `data error`, `insufficient memory`,
`buffer error`, `incompatible version`) — it is zlib's `Z_VERSION_ERROR`, unrelated to firmware
versions. MBOOT does have a `do_checkVersion` command handler, but neither USB-install script calls it.

### Anti-rollback and recovery (verified)

- **AVB rollback indexes.** Every `AVB0` vbmeta struct in both the 2.6.139 and 3.22.314 images has
  `rollback_index = 0` (parsed directly from the image bytes). The chain descriptors put
  `vbmeta_system` at rollback location 2 and `oem` at location 11, the same in both images. AVB
  forbids installing an image whose index is *lower* than the stored one; equal indexes do not block.
  So standard Android Verified Boot does not prevent returning to 2.6.139.
- **The local 2.6.139 image matches this exact unit.** The AVB chain digest — SHA-256 over the main
  `vbmeta`, `vbmeta_system` and `oem` vbmeta blobs concatenated — computes to
  `dbe04ca486886c35a2060694be5d71afaa878709ee7fc5fe7b74827f9855e95e`, byte-for-byte the
  `androidboot.vbmeta.digest` the Elfin reports in its own kernel cmdline. The recovery `.bin` is
  therefore the correct one for this projector. Its full-file SHA-256 is
  `72ae2e7d24ebb0c664024ddffde78eb5d526752c733ff9838c096d36a2ea58f6`.
- **Not fully reversible yet.** No confirmed 3.22.314 → 2.6.139 downgrade on a real Elfin was found,
  the main-system AVB key changed between generations, and XGIMI does not support cross-model files.
  Keep a FAT32 recovery stick with the stock 2.6.139 `.bin` ready before any experiment.

### A second downgrade gate: `bin_time_check`

Separate from AVB, MBOOT runs its own date check before installing a package. Both MBOOTs contain the
strings `bin_time_check`, `bin_time_check failed`, `Build TIME STAMP :` and `FactoryFirmwareTime`. The
check compares the package's build timestamp against the unit's factory-provisioned
`FactoryFirmwareTime` (stored in `xgimicri`) and refuses a package that is **older**. Equal is allowed.

- **Build timestamps** (from the `.bin` headers): 2.6.139 = `1666362685` (2022-10-21), 3.22.314 =
  `1735220723` (2024-12-26). So a downgrade to 2.6.139 passes only if `FactoryFirmwareTime ≤ 1666362685`.
- **`FactoryFirmwareTime` survives the update.** Its CRI reset-policy record in the 3.22.314 MBOOT is
  `factory_reset = @xgimi_skip`, `user_reset = @xgimi_skip` (read directly from the MBOOT bytes), so the
  update does not move it to 3.22.314's timestamp. The gate therefore depends on the preserved factory
  value, not on the newer firmware.
- **The actual value is unknown.** It lives in `xgimicri` (root-only) and is not in the diagnostics,
  the live `logcat` buffer, or any `getprop`; it is logged only when the factory menu's `delivery_time`
  item reads it, which should not be opened. So this cannot be confirmed read-only without root.
- **Likely, not certain.** The unit's installed build date is `ro.build.date.utc = 1666358681`, 4004 s
  *before* the distributed 2.6.139 stamp. A 2022 unit that shipped on 2.6.139 or earlier almost
  certainly has `FactoryFirmwareTime ≤ 1666362685`, so the downgrade should pass — but without the
  value this is an estimate.

## Open items

Resolved by the live flash (2026-12-28):
- ~~Confirm the 3.x MBOOT's secure-boot acceptance on this unit.~~ **Done — it booted.**
- ~~Confirm nothing unit-critical lives only in `factory_a`.~~ **No problem seen — autofocus
  calibration is unchanged and the picture works.**

Still open:
1. Find an Elfin-named 3.22.314 / 3.24.327 image (truly official for XL03A), or get XGIMI to confirm.
2. Whether a normal OTA path from 2.6.139 to 3.x is offered for the Elfin at all (Google GMS handles
   the OTA; XGIMI may simply not have published it for the Elfin's OEM key).
3. Read the unit's `FactoryFirmwareTime` value (needs root or the factory menu) to confirm the
   `bin_time_check` downgrade gate would pass — now relevant only if a **downgrade** back to 2.6.139 is
   ever attempted (the update itself is done).
4. Later `3.24.327` (and newer) updates: whether they arrive as a normal OTA now that the unit is on the
   3.x branch, or still need the manual package.
