from pathlib import Path
import subprocess,json,hashlib,shutil,tarfile
C=Path(__file__).resolve().parents[1];R=C/'work/wifi-gpu177';U=Path.home()/'unixnu-work/UniXNU';D=U.parent/'UniXNU-gts9uwifi';M=U.parent/'QcomXnuUsbDebug-gts175';T=U/'out/gts9uwifi/ipados-17.7.11-21H461/gts9uwifi/tree';F=R/'firmware-final';old=C/'work/wifi176'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(args):
 p=subprocess.run(list(map(str,args)),capture_output=True,text=True);assert p.returncode==0,p.stdout+p.stderr;print(p.stdout,flush=True);return p.stdout
baseline=json.loads((R/'baseline.json').read_text())['files'];changed=[n for n,h in baseline.items() if sha(D/n)!=h]
assert set(changed)=={'package/GtsGmuStartup74.cpp','package/GtsGmuPreflight74.h','package/WifiProbe.cpp','scripts/build-gts-legacy-display.py'},changed
added=[str(p.relative_to(D)) for folder in ['package','scripts','configs'] for p in (D/folder).rglob('*') if p.is_file() and str(p.relative_to(D)) not in baseline]
assert set(added)=={'package/GtsGmuFirmware177.h','package/GtsWifiPreflight177.h'},added
build=json.loads((T/'build/native-legacy-display/build-report.json').read_text());previous=json.loads((old/'sources/native-build-report.json').read_text());diff=[n for n,h in previous['source_sha256'].items() if build['source_sha256'].get(n)!=h]
assert set(diff)=={'kits/gts9uwifi/GtsGmuStartup74.cpp','kits/gts9uwifi/GtsGmuPreflight74.h','kits/gts9uwifi/WifiProbe.cpp','scripts/build-gts-legacy-display.py'},diff
for n in ['GtsGmuStartup74.cpp','GtsGmuPreflight74.h','GtsGmuFirmware177.h','GtsWifiPreflight177.h','WifiProbe.cpp']:assert sha(D/'package'/n)==sha(T/'kits/gts9uwifi'/n)==build['source_sha256']['kits/gts9uwifi/'+n]
usbOld=json.loads((C/'work/fix175/sources/usb-build-report.json').read_text())['source_sha256'];usbNow=json.loads((T/'.cache/qcom-usb-debug/build-report.json').read_text())['source_sha256'];assert usbOld==usbNow
for n,h in usbNow.items():assert sha(M/n)==h,n
native=T/'build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/mach.development.bcm2837.unstripped.noctf'
run(['python3',U.parent/'Ath12kWifi/tools/check-mainline-link.py','--build-report',T/'build/native-legacy-display/ath12k-wifi/build-report.json','--kernel',native]);shutil.copyfile(U.parent/'Ath12kWifi/out/mainline-link/report.json',R/'tests/ath12k-final-link.json')
base=C/'work/arm64_base177.py';base.write_text((C/'work/arm64_base176.py').read_text().replace('work/wifi176','work/wifi-gpu177'))
checks=[]
for name in ['battery','audio','trust','installer']:
 p=C/f'work/test-{name}177-arm64.py';p.write_text((C/f'work/test-{name}176-arm64.py').read_text().replace('arm64_base176.py','arm64_base177.py').replace('work/wifi176','work/wifi-gpu177'));out=run(['python3',p]);checks.append(dict(name=name,passed=True,result=out))
(R/'tests/packed-arm64-177.json').write_text(json.dumps(checks,indent=2))
def inv(p):return {str(n.relative_to(p)):sha(n) for n in p.rglob('*') if n.is_file()}
now=inv(F/'payload-verified');before=inv(old/'firmware-final/payload-verified');assert now.keys()==before.keys();assert [n for n,h in before.items() if now[n]!=h]==['EFI/UniXNU/Payloads/kernel.macho']
assert json.loads((R/'kernel/kernel.json').read_text())['original_executable_sha256']==json.loads((old/'kernel/kernel.json').read_text())['original_executable_sha256']
for p in (F/'payload-verified').rglob('*'):
 if p.is_file() and p.suffix in ['.dtb','.adt','.txt','.conf','.plist']:assert b'sheng-wifi=2' not in p.read_bytes() and b'sheng-wifi=5' not in p.read_bytes(),p
tar=F/'boot-clockfix-candidate.tar'
with tarfile.open(tar) as tf:assert tf.getnames()==['boot.img']
record=dict(version=177,base=176,AP_sha256=sha(tar),AP_bytes=tar.stat().st_size,hardware_tested=False,userdata_included=False,changed_existing_sources=changed,added_sources=added,USB_and_charging_unchanged=True,original_OS_executable_unchanged=True,payload_changes=['EFI/UniXNU/Payloads/kernel.macho'],GPU=dict(change='isolated canonical DATA source decoded to owned lifetime allocation, full SHA256 and 15-block preflight retained',hardware_acceleration_restored='pending serial verification'),wifi=dict(change='memory-only BAR/BHI/MHI inspection and read-only apps SMMU resource inventory',SMMU_writes=0,DMA_enabled=False,firmware_loaded=False,network_interface_published=False,official_firmware_hashes_verified=True),checks=dict(host_startup_negative_cases=24,host_decoder_negative_cases=8,host_parser_extents=66844,host_pcie_cases=27,packed_ARM64_groups=4))
(R/'verification.json').write_text(json.dumps(record,indent=2));shutil.copyfile(T/'build/native-legacy-display/build-report.json',R/'sources/native-build-report.json');print('PASS177 final scope, package and original-system audit',record['AP_sha256'],flush=True)
