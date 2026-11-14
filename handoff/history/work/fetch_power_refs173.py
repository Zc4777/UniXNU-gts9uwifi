from pathlib import Path
import urllib.request
R=Path(__file__).resolve().parent/'power-refs173';R.mkdir(exist_ok=True)
base='https://raw.githubusercontent.com/agcarbajo/ubuntu-galaxy-tab-s9-ultra/main/'
for rel in ['kernel/drivers/sm5714_battery.c','kernel/drivers/sm5440_direct.c','kernel/drivers/sm5714_usbpd.c','kernel/patches/tcpm-use-retained-sink-data-role.patch','kernel/patches/tcpm-adopt-retained-source-ufp-role.patch']:
    blob=urllib.request.urlopen(base+rel,timeout=30).read()
    (R/Path(rel).name).write_bytes(blob);print(rel,len(blob))
