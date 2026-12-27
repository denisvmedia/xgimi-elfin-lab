# Hardware and system

Read from one projector over ADB without root.

| | |
|---|---|
| Platform | MediaTek/MStar `m7632`. Build paths and the firmware folder say MT9612 |
| CPU | 4 × Cortex-A55, 1.15 / 1.35 / 1.5 GHz, 32-bit system |
| GPU | Mali-G52, driver r21p0, OpenGL ES 3.2, Vulkan 1.1 |
| Memory | 1.75 GB visible to the system, 300 MB zram |
| Storage | eMMC, 41 partitions, 8.2 GB for `/data` |
| Wi-Fi and Bluetooth | MediaTek MT7668, one chip on USB |
| System names | model `XK03H`, device `xgimigalileo`, product `aiolia`, board `kenai_db`, project `F131` |
| Android | 10 (API 29), security patch 2022-09-05 |
| Kernel | 4.19.79+, built 2022-10-21 |

The system reports XK03H, but XGIMI publishes this firmware for XL03A.

## Wi-Fi driver

The installed `wlan_mt7668.ko` belongs to the same code base as the [Khadas MT7668U driver](https://github.com/khadas/android_vendor_wifi_driver_mtk_drivers_mt7668u): 2226 of its 2228 function names are there, and the other two are added by the module build.

`/vendor/firmware/wifi_mt7668.cfg`:

- `DisRoaming 1` turns roaming off in the driver. Android can still choose another access point.
- `ChipResetRecover 1` lets the driver reset the chip after a firmware crash. The Bluetooth driver does the reset, so the remote control drops too.
- The driver does not know eight of the options, so they do nothing: `CoexIsoCtrl`, `FddFavorPeak`, `FddPerPkt`, `AgeNullPeriod`, `ActScanFixedInterval`, `ActScanExtProbeReq`, `BusMonMod`, `PDMonitorMode`.

## XGIMI services

Roles are derived from names, logs and service definitions.

| Function | Component |
|---|---|
| Picture, focus, fan and temperature | `gmpf_main`, `xgimi.hardware.gmpf@1.0` |
| Autofocus | `com.xgimi.tof`, `libgmprojectorfocusmanager.so` |
| Keystone correction | `trapezoidServer`, `trapezoidmask`, `com.xgimi.autokst` |
| HDMI input | `com.xgimi.tvinput` |
| Remote control | `com.xgimi.bluetoothservice`, `com.xgimi.xrmservice`, `com.xgimi.misckey` |

## Known crash

The system MKV parser `libmtkmkvextractor.so` crashed four times in nine minutes in `Segment::ParseCues`. Probably one particular file triggers it. Players with their own parser, such as VLC, do not use this code.
