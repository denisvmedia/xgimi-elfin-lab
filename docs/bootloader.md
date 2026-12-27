# Bootloader, unlocking and recovery

Nothing here was tried on the device. It comes from the properties of a running projector and from the text inside the official 2.6.139 firmware file.

## State

- Verified Boot is `green`, the bootloader state is `locked`, dm-verity is enforcing.
- `ro.oem_unlock_supported` is empty, and there is no `frp` partition or OEM lock service. So Android cannot offer the usual "OEM unlocking" switch.
- The bootloader itself has a fastboot mode. It contains the messages of the standard Android commands: `flashing`, `get_unlock_ability`, `unlock`, `unlock_critical` and `wipe user data`.
- The official update script sets `setenv devicestate lock`.

Whether `flashing unlock` is allowed on this model is unknown. Unlocking would erase the user data. It may also affect Widevine and streaming apps.

## Official recovery

XGIMI links firmware for the Elfin on its [support page](https://us.xgimi.com/pages/elfin-support), including version 2.6.139 for model XL03A. The [installation guide](https://cdn.shopify.com/s/files/1/0262/9838/4432/files/Firmware_Installation_Guide-Home-EN-V1.0.pdf) describes the procedure: copy the file to a FAT32 USB disk, plug it in, hold the power button for 5 to 7 seconds while the projector is off, and release it when the fan gets loud.

This is a full reinstall and not a repair of single files. The script inside the image recreates the partition table and erases the user data. It also rewrites `factory_a`, `xgimiconfig` and `xgimisps`, so data that was set for one unit at the factory could be lost. Treat it as a last resort.
