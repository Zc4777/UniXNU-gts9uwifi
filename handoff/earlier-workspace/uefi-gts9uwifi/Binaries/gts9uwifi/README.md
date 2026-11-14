# Binaries/gts9uwifi — vendor DXE driver tree for the SM-X910

This directory is a placeholder: the SM-X910 vendor DXE binaries have not been
imported yet.

## What lives here upstream

`uefi-sheng` carries the Mu-Silicium device binaries as a submodule
(`Project-Silicium/Device-Binaries`). Each device has a directory holding the
stock Qualcomm/Samsung DXE drivers (`QcomPkg/Drivers/{UFS,Clock,Rpmh,Pmic,
Display,SPI,Buttons,Usb*}Dxe`) plus the raw blobs `RawFiles/SecParti.cfg`,
`RawFiles/uefipil.cfg`, `RawFiles/QcomChargerCfg.cfg` and the panel XML.

The submodule ships `gts9wifi/` (Tab S9, SM-X710) but **no `gts9uwifi/`**.

## What the package does meanwhile

`Platforms/Samsung/gts9uwifiPkg/gts9uwifi.fdf` defines

    DEFINE VENDOR_BINARIES = gts9wifi

and every `INF Binaries/$(VENDOR_BINARIES)/...` line resolves through it, so
the firmware builds against the Tab S9 binaries. The two tablets share the
SM8550 boot firmware family, which is enough for the UniXNU stage: with
`GTS9UWIFI_VENDOR_HW = 0` the only vendor module that runs is
`DevicePathDxe`; display comes from `SimpleFbDxe` over the ABL splash buffer,
and storage is not touched by the firmware at all.

## What has to be imported from the tablet

Before flipping `GTS9UWIFI_VENDOR_HW = 1` (stock UFS/clock/charger/display
drivers), dump the SM-X910 firmware and import:

| File | Why it must be the Ultra's own |
| --- | --- |
| `RawFiles/SecParti.cfg` | partition table UFSDxe reads; sizes differ from the Tab S9 |
| `RawFiles/uefipil.cfg` | PIL image list of the X910's firmware |
| `RawFiles/QcomChargerCfg.cfg` | charger limits of the 11 200 mAh pack |
| `RawFiles/Panel_*.xml` | 2960x1848 AMOLED instead of 2560x1600 |

See `docs/03-设备准备与刷机.md` in the porting workspace for the dump recipe.
After the import, change the single `DEFINE VENDOR_BINARIES` line in
`gts9uwifi.fdf` to `gts9uwifi`.
