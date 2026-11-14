from pathlib import Path
import shutil
C=Path(__file__).resolve().parents[1];R=C/'work/wifi176';H=Path.home()/'unixnu-work';D=H/'UniXNU-gts9uwifi'
shutil.copyfile(H/'tools/build-ath12k-gts176.py',D/'scripts/build-ath12k-wifi.py')
p=D/'board.toml';s=p.read_text();s=s.replace('"Sm8550Platform", "AdrenoPM4"]','"Sm8550Platform", "AdrenoPM4", "Ath12kWifi"]');assert '"Ath12kWifi"' in s;p.write_text(s)
p=D/'feeds.toml';s=p.read_text();assert 'name = "Ath12kWifi"' not in s
s+='''
# Production wireless stack staged for Samsung X910; board v176 gates endpoint DMA.
[[source]]
name = "Ath12kWifi"
kind = "driver"
git = "https://github.com/UniXNU/Ath12kWifi.git"
commit = "5f7f5a8a9f02f7ab45ed10a2f226e348c519a838"
''';p.write_text(s)
p=D/'scripts/build-gts-legacy-display.py';s=p.read_text();needle="archive=OUT/'libNativeLegacyDisplay.late.a';archive.unlink(missing_ok=True)"
assert s.count(needle)==1
s=s.replace(needle,'''wifi_build=run(['python3',ROOT/'scripts/build-ath12k-wifi.py',ROOT/'drivers/Ath12kWifi',OUT/'ath12k-wifi'],text=True)
wifi_objects=[Path(line.split(' ',1)[1]) for line in wifi_build.splitlines() if line.startswith('OBJ ')]
require(len(wifi_objects)==125,'Pinned Ath12kWifi production object count')
'''+needle)
s=s.replace('archive,late,gop_late,battery_late,*peripheral_objects,','archive,late,gop_late,battery_late,*peripheral_objects,*wifi_objects,')
assert '*wifi_objects,' in s;p.write_text(s)
p=C/'work/build176.py';s=p.read_text().replace("'--kernelcache',str(U/'out/ipsw/21H461/kernelcache.decompressed')", "'--local-module','driver:Ath12kWifi='+str(U.parent/'Ath12kWifi'),'--kernelcache',str(U/'out/ipsw/21H461/kernelcache.decompressed')");p.write_text(s)
print('STAGED176 Ath12kWifi selected, pinned and linked through board recipe; no runtime start or DMA',flush=True)
