  #
  # The three raw configuration blobs of the boot firmware. They come from the
  # device's own stock firmware: SecParti.cfg is the partition table UFSDxe
  # reads, uefipil.cfg the image list PIL loads, QcomChargerCfg.cfg the charger
  # limits. Until the SM-X910 firmware is dumped they resolve to the gts9wifi
  # copies (VENDOR_BINARIES); check the partition sizes in SecParti.cfg against
  # `sgdisk -p` of the tablet before trusting a write path built from it.
  #
  FILE FREEFORM = A1E235DE-E825-4591-9623-C43175811826 {
    SECTION UI = "SecParti.cfg"
    SECTION RAW = Binaries/gts9wifi/RawFiles/SecParti.cfg
  }

  FILE FREEFORM = 21E9BDD9-6C3F-4F10-84A5-BBEC322741F1 {
    SECTION UI = "uefipil.cfg"
    SECTION RAW = Binaries/gts9wifi/RawFiles/uefipil.cfg
  }

  FILE FREEFORM = 45FE4B7C-150C-45DA-A021-4BEB2048EC6F {
    SECTION UI = "QcomChargerCfg.cfg"
    SECTION RAW = Binaries/gts9wifi/RawFiles/QcomChargerCfg.cfg
  }
