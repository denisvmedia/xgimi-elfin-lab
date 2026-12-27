# Request for the source code

A letter to XGIMI that asks for the complete source under the GPLv2. XGIMI does not list an address for such requests that I could find.

**Subject:** GPLv2 source code request: XGIMI Elfin, firmware 2.6.139

Hello,

I own an XGIMI Elfin projector. Its firmware contains the Linux kernel, which is licensed under the GNU General Public License, version 2. I am requesting the complete corresponding source code for the version installed on my device.

Device and firmware:

- Product: XGIMI Elfin (reported model XK03H, device xgimigalileo, board kenai_db)
- Firmware: 2.6.139
- Build fingerprint: XGIMI/aiolia/xgimigalileo:10/QX/2.6.139:user/release-keys
- Kernel: Linux 4.19.79+, ARM 32-bit, built on Fri Oct 21 21:14:56 HKT 2022
- Compiler: Linaro GCC 4.9-2014.11 (4.9.3 prerelease)
- Platform: MediaTek/MStar m7632

Please include:

1. The full kernel source with all XGIMI and MediaTek changes, including drivers/mstar2 and the exFAT driver.
2. The kernel configuration and the device tree sources for this board.
3. The source of the kernel modules distributed with the firmware that are covered by the GPL. These modules declare a GPL or dual BSD/GPL license: btmtk_usb, btmtk_usb_unify, cfg80211, devnode, dtv_driver, firmware_class, hdcp1x, hdcp2x, iniparser, kdrv_alg, kdrv_dolby_vision, kdrv_platform, kdrv_xc, mali_kbase, mdrv_ldm, mik, mstar_fbdev_mi, mtprealloc_mt7663, mtprealloc_mt7668, mtprealloc_mt7961, uhid, utpa2k, wlan_mt7663, wlan_mt7668, wlan_mt7961. The modules misck, mwgifker and xcker declare the LGPL; please include their source as well.
4. The scripts used to control compilation and installation, as described in section 3 of the GPLv2.

A download link is sufficient. If the source is already published, please send me its address. If another team handles these requests, please forward this message or tell me whom to contact.

Please confirm receipt and tell me when I can expect the source code.

Thank you,
[name]
