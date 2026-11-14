from pathlib import Path
import hashlib,json,subprocess,shutil,tarfile,difflib
C=Path(__file__).resolve().parents[1];R=C/'work/charge-only-v174';F=R/'firmware-final';D=Path.home()/'unixnu-work/UniXNU-gts9uwifi';U=D.parent/'UniXNU';T=U/'out/gts9uwifi/ipados-17.7.11-21H461/gts9uwifi/tree';P=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-11/f-tab-s9-ultra-wifi/work/audio-asp-v172');usb=U/'out/feeds/QcomXnuUsbDebug-f3fe1fcc'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
scope=json.loads((R/'baseline-scope.json').read_text())
for n,digest in scope['unchanged'].items():assert sha(D/'package'/n)==digest,n
for n,digest in scope['USB_inventory'].items():assert sha(usb/n)==digest,n
oldReport=json.loads((P/'sources/native-build-report.json').read_text())['source_sha256'];newReport=json.loads((T/'build/native-legacy-display/build-report.json').read_text())['source_sha256']
changed=[n for n,v in oldReport.items() if newReport.get(n)!=v]
assert changed==['kits/gts9uwifi/GtsBattery167.cpp'],changed
for n in ['GtsBattery167.cpp','GtsCharge174.h']:assert sha(D/'package'/n)==sha(T/'kits/gts9uwifi'/n)
assert json.loads((R/'tests/charge174-host.json').read_text())['source_sha256']==sha(D/'package/GtsCharge174.h')
assert json.loads((R/'tests/vbus174-host.json').read_text())['source_sha256']==sha(D/'package/GtsBattery167.cpp')
built=json.loads((R/'kernel/kernel.json').read_text());old=json.loads((P/'kernel/kernel.json').read_text())
assert built['original_executable_sha256']==old['original_executable_sha256']
raw=(F/'payload-verified/EFI/UniXNU/Payloads/kernel.macho').read_bytes()
for marker in [b'[USB] cold start: repeater',b'GTSCHG174',b'GTSPCM172',b'GTSAMP172']:assert marker in raw,marker
for marker in [b'GTSUSB173',b'GTSCHG173',b'GTSAMP173',b'GTSPCM173']:assert marker not in raw,marker
def inv(root):return {str(p.relative_to(root)):sha(p) for p in root.rglob('*') if p.is_file()}
payload=inv(F/'payload-verified');prior=inv(P/'firmware-final/payload-verified');assert payload.keys()==prior.keys()
assert [k for k in payload if payload[k]!=prior[k]]==['EFI/UniXNU/Payloads/kernel.macho']
base=C/'work/arm64_base174.py';base.write_text((C/'work/arm64_base173.py').read_text().replace('work/audio-path-v173','work/charge-only-v174'))
results=[]
for name in ['battery','audio','trust','installer']:
    s=(C/f'work/test-{name}173-arm64.py').read_text().replace('arm64_base173.py','arm64_base174.py').replace('work/audio-path-v173','work/charge-only-v174')
    target=C/f'work/test-{name}174-arm64.py';target.write_text(s)
    p=subprocess.run(['python3',str(target)],capture_output=True,text=True)
    print(name,p.returncode,p.stdout,p.stderr,flush=True);assert p.returncode==0
    results.append(dict(name=name,passed=True,result=p.stdout))
(R/'tests/packed-arm64-174.json').write_text(json.dumps(results,indent=2))
buildUSB=json.loads((T/'.cache/qcom-usb-debug/build-report.json').read_text())
assert buildUSB['source_sha256']['kernel/QcomXnuUsbDebug.c']==scope['USB_source_sha256']
tar=F/'boot-clockfix-candidate.tar'
with tarfile.open(tar) as tf:assert tf.getnames()==['boot.img']
record=dict(version=174,base=172,charging_only=True,hardware_tested=False,AP_sha256=sha(tar),AP_bytes=tar.stat().st_size,changed_driver_sources=scope['changed'],tracked_172_source_differences=changed,original_OS_executable_sha256=built['original_executable_sha256'],USB_source_sha256=scope['USB_source_sha256'],unchanged_audio=scope['unchanged'],payload_changed=['kernel.macho'],userdata_included=False,checks=dict(charging_policy=38,ADC_transport=10,packed_ARM64_groups=4),limits=['Actual charging requires flash and live current/voltage confirmation','Basic5V charging only; PD/PPS fast charge not enabled','Temperature fallback is fuel-gauge die reading; pack thermistor not implemented'])
(R/'verification.json').write_text(json.dumps(record,indent=2))
for n in ['GtsBattery167.cpp','GtsCharge174.h']:shutil.copyfile(D/'package'/n,R/'sources'/n)
shutil.copyfile(T/'build/native-legacy-display/build-report.json',R/'sources/native-build-report.json');shutil.copyfile(T/'.cache/qcom-usb-debug/build-report.json',R/'sources/usb-build-report.json')
(R/'sources/GtsBattery167.patch').write_text(''.join(difflib.unified_diff((P/'sources/GtsBattery167.cpp').read_text().splitlines(True),(D/'package/GtsBattery167.cpp').read_text().splitlines(True),'172/GtsBattery167.cpp','174/GtsBattery167.cpp')))
text=f'''v174：仅充电，基于172。

Odin AP：F:\\Tab S9 Ultra WIFI\\out\\boot-charge-only-v174.tar
仅含boot.img，保留刚刷好的userdata，不需要再刷userdata或清Data。

改动仅限GtsBattery167.cpp及其充电策略头文件。USB沿用172实际带三星冷启动/repeater补丁的组件，整个USB源码清单哈希逐项一致；喇叭、音频HAL、GPU、显示、按键、系统可执行文件、设备树、信任缓存与Data资源不变。最终payload只有内核变化。

SM5714基础充电恢复：开机60秒后开始尝试；先检查SM5440充电泵未运行且实际输入4.5–5.5V，再按电源分类恢复充电开关与电流限制。SDP/未知500mA，CDP/DCP最多1500mA。没有MUIC寄存器写入，没有USB路由/PD/PPS/喇叭修改。
保留硬件保护；燃料计芯片温度回退用于保守暂停/限流，不等于真实电池包温。高压、未知电压、泵运行、温度异常或通信失败不强制开启。本版不配置PD/PPS快充。

检查通过：38项充电策略、10项实际ADC传输、最终包ARM64电量/功放/信任/安装路径四组，以及172非充电源码、USB初始化、metadata资源与原OS代码哈希核对。实际充电待刷后验证。

刷好进入桌面后，接普通5V充电器等待至少60秒，再保持息屏2–3分钟。我看GTSCHG174和GTSBAT167，确认正向电流及电量趋势。电脑USB口500mA可能只能抵消部分运行耗电。
AP SHA256：{record['AP_sha256']}
来源：https://github.com/agcarbajo/ubuntu-galaxy-tab-s9-ultra/blob/main/kernel/drivers/sm5714_battery.c
'''
out=C/'outputs';dest=Path('/mnt/f/Tab S9 Ultra WIFI/out');notes=dest/'charge-only-v174-20261113';notes.mkdir(exist_ok=False)
for folder in ['sources','tests']:shutil.copytree(R/folder,notes/folder)
for root in [out,notes]:
    (root/'v174充电版说明.txt').write_text(text,encoding='utf-8-sig');shutil.copyfile(R/'verification.json',root/'v174-verification.json')
for path in [out/'boot-charge-only-v174.tar',dest/'boot-charge-only-v174.tar']:
    assert not path.exists();shutil.copyfile(tar,path);assert sha(path)==record['AP_sha256']
shutil.copyfile(F/'manifest.json',notes/'pack-manifest.json')
(dest/'boot-charge-only-v174.sha256').write_text(record['AP_sha256']+'  boot-charge-only-v174.tar\n')
print('PASS174 charging-only AP published',record['AP_sha256'],record['AP_bytes'],flush=True)
