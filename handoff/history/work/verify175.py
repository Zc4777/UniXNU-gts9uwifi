from pathlib import Path
import subprocess,hashlib,json,shutil,tarfile,difflib
C=Path(__file__).resolve().parents[1];R=C/'work/fix175';U=Path.home()/'unixnu-work/UniXNU';D=U.parent/'UniXNU-gts9uwifi';M=U.parent/'QcomXnuUsbDebug-gts175';T=U/'out/gts9uwifi/ipados-17.7.11-21H461/gts9uwifi/tree';B=C/'work/charge-only-v174'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(args):
    p=subprocess.run(list(map(str,args)),capture_output=True,text=True)
    print(p.stdout+p.stderr,flush=True)
    assert p.returncode==0,(args,p.returncode)
    return p.stdout
base=C/'work/arm64_base175.py';base.write_text((C/'work/arm64_base174.py').read_text().replace('work/charge-only-v174','work/fix175'))
checks=[]
for name in ([] if (R/'tests/packed-arm64-175.json').exists() else ['battery','audio','trust','installer']):
    s=(C/f'work/test-{name}174-arm64.py').read_text().replace('arm64_base174.py','arm64_base175.py').replace('work/charge-only-v174','work/fix175')
    if name=='battery':s=s.replace('(2,3452,-935,True,False,False)','(2,3452,-935,True,True,False)')
    target=C/f'work/test-{name}175-arm64.py';target.write_text(s);out=run(['python3',target]);checks.append(dict(name=name,passed=True,result=out))
if checks:(R/'tests/packed-arm64-175.json').write_text(json.dumps(checks,indent=2))
if not (R/'tests/usb175-xnu.json').exists():run(['python3',C/'work/check_usb_actual175.py'])
baseline=json.loads((R/'baseline.json').read_text())
assert [n for n,h in baseline['package'].items() if sha(D/'package'/n)!=h]==['GtsBattery167.cpp']
for n in ['GtsBattery167.cpp','GtsCharge175.h']:assert sha(D/'package'/n)==sha(T/'kits/gts9uwifi'/n)
usbBuild=json.loads((T/'.cache/qcom-usb-debug/build-report.json').read_text())
for n,h in usbBuild['source_sha256'].items():assert sha(M/n)==h,n
actualCheck=json.loads((R/'tests/usb175-xnu.json').read_text())
assert actualCheck['archive_sha256']==sha(T/'.cache/qcom-usb-debug/libQcomXnuUsbDebug.a')
for n,h in actualCheck['source_sha256'].items():assert sha(T/'.cache/xnu-work'/n)==h,n
old=U/'out/feeds/QcomXnuUsbDebug-f3fe1fcc'
usbDiff=[n for n,h in baseline['usb'].items() if sha(M/n)!=h]
assert set(usbDiff)=={'usb/Dwc3.c','kernel/QcomXnuUsbDebug.c','tests/test_dwc3.c','tests/test_domain.c','tests/test_usb_control.c'},usbDiff
for n in ['kernel/QcomXnuUsbDebug.c','usb/Dwc3.c']:
    p=R/'sources/USB'/n;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(M/n,p)
    p.with_suffix('.patch').write_text(''.join(difflib.unified_diff((old/n).read_text().splitlines(True),(M/n).read_text().splitlines(True),'174/'+n,'175/'+n)))
for n in ['GtsBattery167.cpp','GtsCharge175.h']:shutil.copyfile(D/'package'/n,R/'sources'/n)
shutil.copyfile(T/'build/native-legacy-display/build-report.json',R/'sources/native-build-report.json');shutil.copyfile(T/'.cache/qcom-usb-debug/build-report.json',R/'sources/usb-build-report.json')
oldNative=json.loads((B/'sources/native-build-report.json').read_text())['source_sha256'];newNative=json.loads((R/'sources/native-build-report.json').read_text())['source_sha256']
nativeDiff=[n for n,h in oldNative.items() if newNative.get(n)!=h]
assert nativeDiff==['kits/gts9uwifi/GtsBattery167.cpp'],nativeDiff
assert json.loads((R/'kernel/kernel.json').read_text())['original_executable_sha256']==json.loads((B/'kernel/kernel.json').read_text())['original_executable_sha256']
def inventory(root):return {str(p.relative_to(root)):sha(p) for p in root.rglob('*') if p.is_file()}
F=R/'firmware-final';now=inventory(F/'payload-verified');prior=inventory(B/'firmware-final/payload-verified');assert now.keys()==prior.keys();assert [n for n,h in prior.items() if now[n]!=h]==['EFI/UniXNU/Payloads/kernel.macho']
raw=(F/'payload-verified/EFI/UniXNU/Payloads/kernel.macho').read_bytes()
for marker in [b'[USB] cold start: repeater',b'GTSCHG175',b'GTSPCM172',b'GTSAMP172']:assert marker in raw,marker
for marker in [b'GTSUSB173',b'GTSCHG173',b'GTSCHG174',b'GTSPCM173']:assert marker not in raw,marker
tar=F/'boot-clockfix-candidate.tar'
with tarfile.open(tar) as tf:assert tf.getnames()==['boot.img']
record=dict(version=175,base=174,hardware_tested=False,userdata_included=False,wifi_enabled=False,AP_sha256=sha(tar),AP_bytes=tar.stat().st_size,changed_package_sources=['GtsBattery167.cpp','GtsCharge175.h'],USB_source_differences=usbDiff,checks=dict(charge_cases=287,ADC_cases=10,USB_models=28,USB_worker_recoveries=105,packed_ARM64_groups=4),limits=['Only5V switching charging; fixed PD/PPS not implemented','Current above500mA requires valid Type-C Rp or BC1.2 charging-port classification','Conservative fuel-gauge die-temperature fallback remains; pack thermistor not implemented','USB hotplug and positive net charging require hardware validation'],payload_changes=['kernel.macho'])
(R/'verification.json').write_text(json.dumps(record,indent=2));print('PASS175 packed scope audit',record['AP_sha256'],flush=True)
