from pathlib import Path
import subprocess,json,hashlib,resource
C=Path(__file__).resolve().parents[1];M=Path('/home/zc4777/unixnu-work/UniXNU/out/feeds/QcomXnuUsbDebug-f3fe1fcc')
fixture=C/'work/recovery-from173/withdrawn173-test_dwc3.c'
exe='/tmp/current-usb-recovery-audit'
subprocess.run(['clang','-std=c11','-I'+str(M),str(fixture),str(M/'usb/Dwc3.c'),'-o',exe],check=True)
def no_core():resource.setrlimit(resource.RLIMIT_CORE,(0,0))
p=subprocess.run([exe],capture_output=True,text=True,preexec_fn=no_core)
assert p.returncode!=0 and 'dwc3_recover(dev)==0 && producer==0' in p.stderr
report=dict(firmware_changed=False,hardware_commands_sent=False,source_sha256=hashlib.sha256((M/'usb/Dwc3.c').read_bytes()).hexdigest(),model='actual172/174 DWC3 source with controlled MMIO/DMA peer',confirmed_defect='recovery resets softwareevent_offset but hardware producer stays at old position',result=p.stderr.strip(),limit='proves recovery defect, not which controller/Type-C state occurred during the physical cable unplug')
(C/'outputs/USB重连审查.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,ensure_ascii=False,indent=2))
