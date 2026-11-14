from pathlib import Path
import urllib.request
R=Path(__file__).resolve().parent/'audio-refs173'
for name in ['scripts/stage-release-firmware.py','scripts/build-rootfs-overlay.sh','scripts/build-mainline-kernel.sh']:
    b=urllib.request.urlopen('https://raw.githubusercontent.com/agcarbajo/ubuntu-galaxy-tab-s9-ultra/main/'+name,timeout=30).read()
    (R/Path(name).name).write_bytes(b)
    lines=b.decode().splitlines()
    for i,line in enumerate(lines):
        if any(x in line.lower() for x in ['tplg','topology','pmos','postmarket']):
            print(name,i+1,'\n'.join(lines[max(0,i-3):i+5]))
