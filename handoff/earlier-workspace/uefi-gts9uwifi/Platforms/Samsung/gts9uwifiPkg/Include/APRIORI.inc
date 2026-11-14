APRIORI DXE {
  INF MdeModulePkg/Core/Dxe/DxeMain.inf
  INF MdeModulePkg/Universal/PCD/Dxe/Pcd.inf

!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/EnvDxe/EnvDxe.inf
!endif

  INF MdeModulePkg/Universal/ReportStatusCodeRouter/RuntimeDxe/ReportStatusCodeRouterRuntimeDxe.inf
  INF MdeModulePkg/Universal/StatusCodeHandler/RuntimeDxe/StatusCodeHandlerRuntimeDxe.inf
  INF MdeModulePkg/Core/RuntimeDxe/RuntimeDxe.inf
  INF ArmPkg/Drivers/CpuDxe/CpuDxe.inf
  INF ArmPkg/Drivers/ArmGicDxe/ArmGicDxe.inf
  INF EmbeddedPkg/MetronomeDxe/MetronomeDxe.inf
  INF ArmPkg/Drivers/TimerDxe/TimerDxe.inf

!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/SmemDxe/SmemDxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/DALSYSDxe/DALSYSDxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/HWIODxe/HWIODxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/ChipInfoDxe/ChipInfoDxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/PlatformInfoDxe/PlatformInfoDxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/HALIOMMUDxe/HALIOMMUDxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/ULogDxe/ULogDxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/IPCCDxe/IPCCDxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/GLinkDxe/GLinkDxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/CmdDbDxe/CmdDbDxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/PwrUtilsDxe/PwrUtilsDxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/NpaDxe/NpaDxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/RpmhDxe/RpmhDxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/VcsDxe/VcsDxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/ClockDxe/ClockDxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/ICBDxe/ICBDxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/ShmBridgeDxe/ShmBridgeDxeLA.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/TzDxe/ScmDxeCompat.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/TLMMDxe/TLMMDxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/I2CDxe/I2CDxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/SPMIDxe/SPMIDxe.inf
!endif

  INF MdeModulePkg/Universal/ResetSystemRuntimeDxe/ResetSystemRuntimeDxe.inf

!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/PmicDxe/PmicDxeLa.inf
!endif
  INF MdeModulePkg/Universal/Disk/DiskIoDxe/DiskIoDxe.inf
  INF MdeModulePkg/Universal/Disk/PartitionDxe/PartitionDxe.inf

  INF MdeModulePkg/Universal/Disk/UnicodeCollation/EnglishDxe/EnglishDxe.inf

!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/SdccDxe/SdccDxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/UFSDxe/UFSDxe.inf
!endif

  INF FatPkg/EnhancedFatDxe/Fat.inf

!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/TzDxe/TzDxeLA.inf
!endif

  INF MdeModulePkg/Universal/Variable/RuntimeDxe/VariableRuntimeDxe.inf

!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/DDRInfoDxe/DDRInfoDxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/SamsungDxe/SubPmicDxe/SubPmicDxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/SamsungDxe/CcicDxe/CcicDxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/SamsungDxe/RedriverDxe/RedriverDxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/SamsungDxe/MuicDxe/MuicDxe.inf
!endif

!if $(USE_CUSTOM_DISPLAY_DRIVER) == 1
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/DisplayDxe/DisplayDxe.inf
!endif
!else
  # The ABL leaves the panel scanning out the last splash frame; SimpleFbDxe
  # republishes that buffer as GOP, which is what the UniXNU menu draws into.
  INF SiliciumPkg/Drivers/SimpleFbDxe/SimpleFbDxe.inf
!endif

!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/PILProxyDxe/PILProxyDxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/PILDxe/PILDxe.inf
!endif

  INF MdeModulePkg/Universal/WatchdogTimerDxe/WatchdogTimer.inf
  INF MdeModulePkg/Universal/SecurityStubDxe/SecurityStubDxe.inf
  INF EmbeddedPkg/EmbeddedMonotonicCounter/EmbeddedMonotonicCounter.inf
  INF EmbeddedPkg/RealTimeClockRuntimeDxe/RealTimeClockRuntimeDxe.inf
  INF MdeModulePkg/Universal/PrintDxe/PrintDxe.inf
  INF MdeModulePkg/Universal/DevicePathDxe/DevicePathDxe.inf
  INF MdeModulePkg/Universal/CapsuleRuntimeDxe/CapsuleRuntimeDxe.inf
  INF MdeModulePkg/Universal/HiiDatabaseDxe/HiiDatabaseDxe.inf
  INF MdeModulePkg/Universal/BdsDxe/BdsDxe.inf

!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/SPIDxe/SPIDxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/UsbPwrCtrlDxe/UsbPwrCtrlDxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/UsbfnDwc3Dxe/UsbfnDwc3Dxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/XhciPciEmulationDxe/XhciPciEmulationDxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/XhciDxe/XhciDxe.inf
!endif

  INF MdeModulePkg/Bus/Usb/UsbBusDxe/UsbBusDxe.inf
  INF MdeModulePkg/Bus/Usb/UsbKbDxe/UsbKbDxe.inf
  INF MdeModulePkg/Bus/Usb/UsbMassStorageDxe/UsbMassStorageDxe.inf

!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/UsbMsdDxe/UsbMsdDxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/UsbDeviceDxe/UsbDeviceDxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/UsbConfigDxe/UsbConfigDxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/ButtonsDxe/ButtonsDxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/TsensDxe/TsensDxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/LimitsDxe/LimitsDxe.inf
!endif
!if $(USE_CUSTOM_DISPLAY_DRIVER) == 1
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/CPRDxe/CPRDxe.inf
!endif
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/GpiDxe/GpiDxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/UCDxe/UCDxe.inf
!endif
!if $(GTS9UWIFI_VENDOR_HW) == 1
  INF Binaries/gts9wifi/QcomPkg/Drivers/RNGDxe/RngDxe.inf
!endif

  INF EmbeddedPkg/SimpleTextInOutSerial/SimpleTextInOutSerial.inf
  INF MdeModulePkg/Universal/Console/ConPlatformDxe/ConPlatformDxe.inf
  INF MdeModulePkg/Universal/Console/ConSplitterDxe/ConSplitterDxe.inf
  INF MdeModulePkg/Universal/Console/GraphicsConsoleDxe/GraphicsConsoleDxe.inf

}
