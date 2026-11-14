##
#  Samsung Galaxy Tab S9 Ultra (Wi-Fi), SM-X910, Qualcomm SM8550-AC (kalama).
#
#  Derived from Platforms/Samsung/gts9wifiPkg (Tab S9, SM-X710) with the UniXNU
#  module set of Platforms/Xiaomi/shengPkg. The only hardware values that change
#  are the panel geometry, the SMBIOS identity and the platform GUID; the
#  memory reservations are shared with gts9wifi and are re-measured from the
#  SM-X910 ABL memory map before the first flash (see PORTING.md).
#
#  Copyright (c) 2011 - 2022, ARM Limited. All rights reserved.
#  Copyright (c) 2014, Linaro Limited. All rights reserved.
#  Copyright (c) 2015 - 2020, Intel Corporation. All rights reserved.
#  Copyright (c) 2018, Bingxing Wang. All rights reserved.
#  Copyright (c) Microsoft Corporation.
#
#  SPDX-License-Identifier: BSD-2-Clause-Patent
##

################################################################################
#
# Defines Section - statements that will be processed to create a Makefile.
#
################################################################################
[Defines]
  PLATFORM_NAME                  = gts9uwifi
  PLATFORM_GUID                  = B7C4E1A2-6D31-4F0B-9E57-2C8A41D3F6B9
  PLATFORM_VERSION               = 0.1
  DSC_SPECIFICATION              = 0x00010005
  OUTPUT_DIRECTORY               = Build/gts9uwifiPkg
  SUPPORTED_ARCHITECTURES        = AARCH64
  BUILD_TARGETS                  = RELEASE|DEBUG
  SKUID_IDENTIFIER               = DEFAULT
  FLASH_DEFINITION               = gts9uwifiPkg/gts9uwifi.fdf
  USE_CUSTOM_DISPLAY_DRIVER      = 0

  #
  # 0 = only the Project Mu / Silicium drivers: the ABL splash framebuffer keeps
  #     scanning out and SimpleFbDxe publishes a GOP over it. This is the mode
  #     the UniXNU boot manager runs in on sheng.
  # 1 = also load the stock Samsung vendor DXE drivers (UFS, clocks, PMIC, USB,
  #     charger, ...). The gts9wifi package documents that their display chain
  #     blanks the panel once ClockDxe runs; keep 0 until that is solved here.
  #
  GTS9UWIFI_VENDOR_HW           = 0

  #
  # 0 = SM8550-AB
  # 1 = SM8550-AC ("for Galaxy"), which is what the Tab S9 family carries.
  #
  SOC_TYPE                       = 1

  #
  # 1 = also load just the Qualcomm clock / RPMh / NPA stack and the UFS DXE
  #     driver, so the UFS controller is initialised and its clocks are voted
  #     (GPLL0 included) before the payload runs. Nothing else of the Samsung
  #     stack - in particular no display driver - is pulled in.
  #
  GTS9UWIFI_UFS_HW                = 0

  #
  # 1 = load only the USB device-mode drivers (dwc3 function, config, mass
  #     storage). Used to get a host-visible USB device while UEFI is up.
  #
  GTS9UWIFI_USB_HW                = 0



  #
  # 1 = the firmware volume also carries UniXNU, UniXNUDxe, the RAM disk driver
  #     and DarwinBoot (the UniXNU boot chain). Set to 0 to build a bare
  #     Mu-Silicium firmware for bring-up.
  #
  UNIXNU_PAYLOAD                 = 1

!include KailuaPkg/KailuaPkg.dsc.inc

!if ($(USE_CUSTOM_DISPLAY_DRIVER) == 1) && ($(GTS9UWIFI_VENDOR_HW) == 0)
  !error The stock DisplayDxe chain needs GTS9UWIFI_VENDOR_HW = 1
!endif

[PcdsFixedAtBuild]
  #
  # DDR Memory
  #
  gArmTokenSpaceGuid.PcdSystemMemoryBase|0x80000000

  #
  # UEFI Stack
  #
  gArmPlatformTokenSpaceGuid.PcdCPUCoresStackBase|0xA760D000
  gArmPlatformTokenSpaceGuid.PcdCPUCorePrimaryStackSize|0x40000

  #
  # SMBIOS
  #
  gSiliciumPkgTokenSpaceGuid.PcdSmbiosSystemManufacturer|"Samsung"
  gSiliciumPkgTokenSpaceGuid.PcdSmbiosSystemModel|"Galaxy Tab S9 Ultra (Wi-Fi)"
  gSiliciumPkgTokenSpaceGuid.PcdSmbiosSystemRetailModel|"gts9uwifi"
  gSiliciumPkgTokenSpaceGuid.PcdSmbiosSystemRetailSku|"Galaxy_Tab_S9_Ultra_(Wi-Fi)_gts9uwifi"
  gSiliciumPkgTokenSpaceGuid.PcdSmbiosSystemBoardModel|"Galaxy Tab S9 Ultra (Wi-Fi)"

  #
  # Simple Frame Buffer
  #
  # The 14.6" AMOLED is 2960x1848. ABL leaves that mode scanning out and
  # SimpleFbDxe publishes it as GOP; the width has to match the ABL stride or
  # the console is skewed. The stride assumption (stride == width) is the same
  # unverified one the gts9wifi package carries: confirm it with the first
  # firmware photo and correct PcdFrameBufferStride if it is padded.
  #
  gSiliciumPkgTokenSpaceGuid.PcdFrameBufferWidth|2960
  gSiliciumPkgTokenSpaceGuid.PcdFrameBufferHeight|1848
  gSiliciumPkgTokenSpaceGuid.PcdFrameBufferColorDepth|32

  #
  # Platform PEI
  #
  gQcomPkgTokenSpaceGuid.PcdPlatformType|"LA"

!if $(GTS9UWIFI_VENDOR_HW) == 0
  # PlatformPeim otherwise scans the leftover FD window of the stock firmware
  # and calls into its scheduler protocol, which nothing provides here.
  gQcomPkgTokenSpaceGuid.PcdBuildXblHobs|FALSE
!endif

[LibraryClasses]
  #
  # Memory Libraries
  #
  MemoryMapLib|gts9uwifiPkg/Library/MemoryMapLib/MemoryMapLib.inf

  #
  # QCOM Libraries
  #
  ConfigurationMapLib|gts9uwifiPkg/Library/ConfigurationMapLib/ConfigurationMapLib.inf

  FdtLib|MdePkg/Library/BaseFdtLib/BaseFdtLib.inf

!if $(UNIXNU_PAYLOAD) == 1
  UniXNULib|UniXNUPkg/Library/UniXNULib/UniXNULib.inf
!endif

[Components]
  #
  # ACPI Tables
  #
  #gts9uwifi/AcpiTables.inf

!if $(UNIXNU_PAYLOAD) == 1
  #
  # UniXNU boot chain. The FDF has to list the same modules.
  #
  UniXNUPkg/Application/UniXNU/UniXNU.inf
  UniXNUPkg/Driver/UniXNUDxe/UniXNUDxe.inf
  UniXNUPkg/Driver/UniXNURamDiskDxe/UniXNURamDiskDxe.inf
  DarwinBootPkg/Driver/DarwinBoot.inf
!endif

  #
  # Hardware keys as a console input device. Vendored from
  # Platforms/Xiaomi/shengPkg: it reads the PMIC PON peripheral (power,
  # volume down) and PM8550 GPIO6 (volume up) through the SPMI arbiter at
  # 0xC400000, which is the same wiring this tablet has
  # (`pm8550_gpios 6` for volume up in the stock device tree). Without it the
  # boot manager reports "[Bds] Connect ConIn failed" and cannot be navigated.
  #
  gts9uwifiPkg/Drivers/ShengKeyInputDxe/ShengKeyInputDxe.inf
  #
  # Adds the free DRAM the firmware FDT describes to the GCD map. Without it the
  # boot services heap is what the ABL memory map leaves (about 69 MiB here), and
  # DarwinBoot fails at "AllocatePoolPages: failed to allocate 12452 pages"
  # when it copies the 48 MiB kernel.
  #
  gts9uwifiPkg/Drivers/ShengBootMemoryDxe/ShengBootMemoryDxe.inf

