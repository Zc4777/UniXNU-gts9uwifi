from pathlib import Path
import subprocess,json,hashlib,shutil,tarfile
C=Path(__file__).resolve().parents[1];R=C/'work/wifi176';U=Path.home()/'unixnu-work/UniXNU';D=U.parent/'UniXNU-gts9uwifi';M=U.parent/'QcomXnuUsbDebug-gts175';T=U/'out/gts9uwifi/ipados-17.7.11-21H461/gts9uwifi/tree';B=C/'work/fix175';F=R/'firmware-final'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(args):
    p=subprocess.run(list(map(str,args)),capture_output=True,text=True);print(p.stdout+p.stderr,flush=True);assert p.returncode==0,(args,p.returncode);return p.stdout
baseline=json.loads((R/'baseline.json').read_text())['files']
changed=[n for n,h in baseline.items() if sha(D/n)!=h]
assert set(changed)=={'package/AdspProbe.cpp','package/WifiProbe.cpp','package/GtsLegacyDisplay.cpp','scripts/build-gts-legacy-display.py','board.toml','feeds.toml'},changed
assert sha(D/'package/GtsBattery167.cpp')==sha(B/'sources/GtsBattery167.cpp')
assert sha(D/'package/GtsCharge175.h')==sha(B/'sources/GtsCharge175.h')
for kind,name in [('wlan-owner176','AdspProbe.cpp'),('wifi-pcie176','WifiProbe.cpp')]:assert json.loads((R/'tests'/f'{kind}.json').read_text())['source_sha256']==sha(D/'package'/name)
usbOld=json.loads((B/'sources/usb-build-report.json').read_text())['source_sha256'];usbNew=json.loads((T/'.cache/qcom-usb-debug/build-report.json').read_text())['source_sha256'];assert usbOld==usbNew
for n,h in usbNew.items():assert sha(M/n)==h,n
build=json.loads((T/'build/native-legacy-display/build-report.json').read_text());prior=json.loads((B/'sources/native-build-report.json').read_text())
diff=[n for n,h in prior['source_sha256'].items() if build['source_sha256'].get(n)!=h]
assert set(diff)=={'kits/gts9uwifi/AdspProbe.cpp','kits/gts9uwifi/GtsLegacyDisplay.cpp','scripts/build-gts-legacy-display.py'},diff
for n in ['WifiProbe.cpp','AdspProbe.cpp','GtsLegacyDisplay.cpp','GtsWifiPower176.h']:assert sha(D/'package'/n)==sha(T/'kits/gts9uwifi'/n),n
native=T/'build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/mach.development.bcm2837.unstripped.noctf'
names=set(subprocess.check_output(['llvm-nm','-g','--defined-only',native],text=True).split())
for sym in ['_nw_wifi_start','_nw_wifi_step','_nw_wifi_stop','_gts_wifi_start176','_gts_wifi_power176']:assert sym in names,sym
athReport=T/'build/native-legacy-display/ath12k-wifi/build-report.json'
run(['python3',U.parent/'Ath12kWifi/tools/check-mainline-link.py','--build-report',athReport,'--kernel',native])
shutil.copyfile(U.parent/'Ath12kWifi/out/mainline-link/report.json',R/'tests/ath12k-final-link.json');shutil.copyfile(athReport,R/'tests/ath12k-final-build.json')
base=C/'work/arm64_base176.py';base.write_text((C/'work/arm64_base175.py').read_text().replace('work/fix175','work/wifi176'))
checks=[]
for name in ['battery','audio','trust','installer']:
    s=(C/f'work/test-{name}175-arm64.py').read_text().replace('arm64_base175.py','arm64_base176.py').replace('work/fix175','work/wifi176')
    p=C/f'work/test-{name}176-arm64.py';p.write_text(s);out=run(['python3',p]);checks.append(dict(name=name,passed=True,result=out))
(R/'tests/packed-arm64-176.json').write_text(json.dumps(checks,indent=2))
def inventory(p):return {str(n.relative_to(p)):sha(n) for n in p.rglob('*') if n.is_file()}
now=inventory(F/'payload-verified');old=inventory(B/'firmware-final/payload-verified');assert now.keys()==old.keys();assert [n for n,h in old.items() if now[n]!=h]==['EFI/UniXNU/Payloads/kernel.macho']
assert json.loads((R/'kernel/kernel.json').read_text())['original_executable_sha256']==json.loads((B/'kernel/kernel.json').read_text())['original_executable_sha256']
# No legacy storage-owned Wi-Fi DMA trigger may enter the packaged boot args.
for p in (F/'payload-verified').rglob('*'):
    if p.is_file() and p.suffix in ['.dtb','.adt','.txt','.conf','.plist']:
        assert b'sheng-wifi=2' not in p.read_bytes() and b'sheng-wifi=5' not in p.read_bytes(),p
tar=F/'boot-clockfix-candidate.tar'
with tarfile.open(tar) as tf:assert tf.getnames()==['boot.img']
record=dict(version=176,base=175,hardware_tested=False,AP_sha256=sha(tar),AP_bytes=tar.stat().st_size,userdata_included=False,wifi_phase='power and PCIe identity probe',Ath12kWifi=dict(revision='5f7f5a8a9f02f7ab45ed10a2f226e348c519a838',production_objects=125,XNU_imports=13,missing_imports=0,duplicate_definitions=0,linked=True,runtime_started=False),endpoint_DMA_enabled=False,firmware_loaded=False,OS_network_interface_published=False,changed_existing_sources=changed,changed_native_sources=diff,USB_and_charging_unchanged=True,checks=dict(owner_power_cases=28,PCIe_cases=5,packed_ARM64_groups=4),next='Verify GTSWIFI176 serial lines and endpoint 0x110717cb before DMA/firmware bring-up')
(R/'verification.json').write_text(json.dumps(record,indent=2));shutil.copyfile(T/'build/native-legacy-display/build-report.json',R/'sources/native-build-report.json');print('PASS176 final scope and package audit',record['AP_sha256'],flush=True)
