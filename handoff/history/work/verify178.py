from pathlib import Path
import hashlib,json,subprocess,shutil,tarfile,struct
C=Path(__file__).resolve().parents[1];R=C/'work/wifi178';old=C/'work/wifi-gpu177';U=Path.home()/'unixnu-work/UniXNU';D=U.parent/'UniXNU-gts9uwifi';P=D/'package';T=U/'out/gts9uwifi/ipados-17.7.11-21H461/gts9uwifi/tree';F=R/'firmware-final'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(args):
 p=subprocess.run(list(map(str,args)),capture_output=True,text=True);assert not p.returncode,p.stdout+p.stderr;print(p.stdout,flush=True);return p.stdout
baseline=json.loads((R/'baseline.json').read_text())['files'];changed=[n for n,h in baseline.items() if sha(D/n)!=h];assert set(changed)=={'package/WifiProbe.cpp','scripts/build-gts-legacy-display.py'},changed
added=[str(p.relative_to(D)) for folder in ['package','scripts','configs'] for p in (D/folder).rglob('*') if p.is_file() and str(p.relative_to(D)) not in baseline]
assert len(added)==13 and all(Path(n).name.startswith('GtsWifi') for n in added),added
build=json.loads((T/'build/native-legacy-display/build-report.json').read_text());prior=json.loads((old/'sources/native-build-report.json').read_text());diff=[n for n,h in prior['source_sha256'].items() if build['source_sha256'].get(n)!=h];assert set(diff)=={'kits/gts9uwifi/WifiProbe.cpp','scripts/build-gts-legacy-display.py'},diff
for n in added:
 name=Path(n).name;assert sha(D/n)==sha(T/'kits/gts9uwifi'/name)==build['source_sha256']['kits/gts9uwifi/'+name],n
for n in ['GtsGmuStartup74.cpp','GtsGmuPreflight74.h','GtsGmuFirmware177.h','GtsCharge175.h','GtsBattery167.cpp','AdspProbe.cpp','AudioProbe.cpp']:assert sha(P/n)==baseline['package/'+n],n
usbOld=json.loads((C/'work/fix175/sources/usb-build-report.json').read_text())['source_sha256'];usbNow=json.loads((T/'.cache/qcom-usb-debug/build-report.json').read_text())['source_sha256'];assert usbOld==usbNow
for n,h in usbNow.items():assert sha(U.parent/'QcomXnuUsbDebug-gts175'/n)==h,n
native=T/'build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/mach.development.bcm2837.unstripped.noctf'
run(['python3',U.parent/'Ath12kWifi/tools/check-mainline-link.py','--build-report',T/'build/native-legacy-display/ath12k-wifi/build-report.json','--kernel',native]);shutil.copyfile(U.parent/'Ath12kWifi/out/mainline-link/report.json',R/'tests/ath12k-final-link.json')
names={}
for line in subprocess.check_output(['llvm-nm','-an',native],text=True).splitlines():
 x=line.split()
 if len(x)==3 and x[1] in 'TtSsDdBb':names[x[2]]=int(x[0],16)
for name in ['_gts_wifi_run178','_gts_wifi_dma_prepare178','_gts_wifi_dma_observe178','_gts_wifi_firmware_prepare178','_gts_wifi_firmware_get178','_pmap_cache_attributes']:assert name in names,name
base=C/'work/arm64_base178.py';base.write_text((C/'work/arm64_base177.py').read_text().replace('work/wifi-gpu177','work/wifi178'))
groups=[]
for name in ['battery','audio','trust','installer']:
 p=C/f'work/test-{name}178-arm64.py';p.write_text((C/f'work/test-{name}177-arm64.py').read_text().replace('arm64_base177.py','arm64_base178.py').replace('work/wifi-gpu177','work/wifi178'));groups.append(dict(name=name,result=run(['python3',p]),passed=True))
p=C/'work/test-gpu178-arm64.py';p.write_text((C/'work/test-gpu177-arm64.py').read_text().replace('work/wifi-gpu177','work/wifi178').replace('arm64_base177.py','arm64_base178.py').replace('gpu177-packed-arm64.json','gpu178-packed-arm64.json'));groups.append(dict(name='GPU',result=run(['python3',p]),passed=True))
(R/'tests/packed-arm64-178.json').write_text(json.dumps(groups,indent=2))
# Parse the actual packed Mach-O; verify every firmware byte and file-backed
# non-executable placement, not merely the intermediate object or source file.
import sys
sys.path[:0]=[str(T/'kits/NativePrelink'),str(T/'kits/XnuPrelink')];from native_prelink import macho,backed_offset
kernel=F/'payload-verified/EFI/UniXNU/Payloads/kernel.macho';raw=kernel.read_bytes();info=macho(raw);manifest=json.loads((R/'firmware/manifest.json').read_text());fw=[]
for name,tag in [('amss.bin','amss'),('m3.bin','m3'),('board-2.bin','board2'),('board.bin','board')]:
 at=names['_gts_wifi_fw_'+tag+'178'];end=names['_gts_wifi_fw_'+tag+'178_end'];expected=manifest['files'][name];assert end-at==expected['bytes'];off=backed_offset(info['segments'],at,end-at,len(raw));data=raw[off:off+end-at];assert hashlib.sha256(data).hexdigest()==expected['sha256'];sec=next(s for g in info['segments'] for s in g['sections'] if s['va']<=at and end<=s['va']+s['size']);assert sec['name']=='__wlan_fw178' and not at&4095
 if name=='board.bin':assert data.startswith(b'\x7fELF')
 fw.append(dict(name=name,bytes=len(data),SHA256=hashlib.sha256(data).hexdigest(),section=sec['name'],file_backed=True))
(R/'tests/packed-firmware178.json').write_text(json.dumps(dict(passed=True,hardware=False,files=fw),indent=2))
def inv(p):return {str(n.relative_to(p)):sha(n) for n in p.rglob('*') if n.is_file()}
now=inv(F/'payload-verified');before=inv(old/'firmware-final/payload-verified');assert now.keys()==before.keys();assert [n for n,h in before.items() if now[n]!=h]==['EFI/UniXNU/Payloads/kernel.macho']
assert json.loads((R/'kernel/kernel.json').read_text())['original_executable_sha256']==json.loads((old/'kernel/kernel.json').read_text())['original_executable_sha256']
tar=F/'boot-clockfix-candidate.tar'
with tarfile.open(tar) as tf:assert tf.getnames()==['boot.img']
for n in ['host-tests178','firmware178']:assert json.loads((R/f'tests/{n}.json').read_text())['passed']
record=dict(version=178,base=177,AP_sha256=sha(tar),AP_bytes=tar.stat().st_size,hardware_tested=False,userdata_included=False,USB_and_charging_unchanged=True,GPU_sources_unchanged=True,original_OS_executable_unchanged=True,changed_existing_sources=changed,added_sources=added,changed_prior_native_sources=diff,payload_changes=['EFI/UniXNU/Payloads/kernel.macho'],wifi=dict(runtime_started_by_candidate=True,hardware_runtime_verified=False,firmware='official HMT1.1.c7-00108, complete SHA256 before use',board_fallback='official API2 chip2/board255/subsystem17cb:1107 ELF, unchanged wrapper',DMA='private native-S1, 128MiB normal-NC, SID0x1401 only; real CPU cache verification and context/global fault IRQs required',SMMU_global_reset=False,UFS_DMA_reused=False,scan='one diagnostic scan requested after radio ready',OS_network_interface=False,association_DHCP_verified=False),checks=dict(DMA_policy_cases=23,allocator_mixed_operations=10000,full_firmware_loader_cases=12,SMMU_program_IO_failure_cases=86,SMMU_stream_IO_failure_cases=368,ARM64_regression_groups=5,packed_firmware_files=4))
(R/'verification.json').write_text(json.dumps(record,indent=2));shutil.copyfile(T/'build/native-legacy-display/build-report.json',R/'sources/native-build-report.json');print('PASS178 scope, packaged firmware and original-system audit',record['AP_sha256'],flush=True)
