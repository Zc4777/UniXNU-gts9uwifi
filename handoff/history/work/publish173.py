from pathlib import Path
import json,hashlib,shutil,tarfile,difflib,subprocess
C=Path(__file__).resolve().parents[1];R=C/'work/audio-path-v173';F=R/'firmware-final';D=Path.home()/'unixnu-work/UniXNU-gts9uwifi';U=D.parent/'UniXNU';M=D.parent/'QcomXnuUsbDebug';T=U/'out/gts9uwifi/ipados-17.7.11-21H461/gts9uwifi/tree'
P=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-11/f-tab-s9-ultra-wifi/work/audio-asp-v172')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def inv(p):return {str(x.relative_to(p)):sha(x) for x in p.rglob('*') if x.is_file()}
assert 'Kernel173' not in (R/'kernel/build.log').read_text() # build log contains commands; success attested by kernel metadata below
build=json.loads((R/'kernel/kernel.json').read_text());old=json.loads((P/'kernel/kernel.json').read_text())
assert build['candidate_sha256']==sha(R/'kernel/kernel.original.macho')
assert build['original_executable_sha256']==old['original_executable_sha256']
manifest=json.loads((F/'manifest.json').read_text());assert manifest['inputs']['candidate_kernel']['sha256']==build['candidate_sha256']
files=inv(F/'payload-verified');prior=inv(P/'firmware-final/payload-verified');kernel='EFI/UniXNU/Payloads/kernel.macho'
assert set(files)==set(prior) and [n for n in files if files[n]!=prior[n]]==[kernel]
data=(F/'payload-verified'/kernel).read_bytes()
for marker in [b'GTSAMP173',b'GTSCLK173',b'GTSPINS173',b'GTSPCM173',b'GTSCHG173',b'GTSUSB173',b'GTSFW171',b'GTSBL170',b'GTSPANEL169']:
    assert marker in data,marker
for name in ['GtsCharge173.h','GtsBattery167.cpp','AudioProbe.cpp']:
    assert sha(T/'kits/gts9uwifi'/name)==sha(D/'package'/name),name
assert json.loads((R/'tests/charge173-host.json').read_text())['source_sha256']==sha(D/'package/GtsCharge173.h')
for name,src in [('audio-diag173-host.json','AudioProbe.cpp'),('vbus173-host.json','GtsBattery167.cpp')]:assert json.loads((R/'tests'/name).read_text())['source_sha256']==sha(D/'package'/src)
usbBuild=json.loads((T/'.cache/qcom-usb-debug/build-report.json').read_text());models=json.loads((R/'tests/usb173-models.json').read_text())
assert usbBuild['source_sha256']['usb/Dwc3.c']==models['source_sha256']['usb/Dwc3.c']==sha(M/'usb/Dwc3.c')
regress=json.loads((R/'tests/final-arm64-tests173.json').read_text());assert len(regress)==11 and all(r['exit']==0 for r in regress)
tar=F/'boot-clockfix-candidate.tar'
with tarfile.open(tar) as tf:assert tf.getnames()==['boot.img']
assert (F/'boot.img').stat().st_size==100663296 and tar.stat().st_size==100669440
for p in (D/'package').iterdir():
    if p.is_file() and p.suffix in ['.h','.c','.cpp','.mm','.S','.py']:shutil.copyfile(p,R/'sources'/p.name)
for name in ['usb','kernel','include','soc','scripts','tests','patches','docs']:
    shutil.copytree(M/name,R/'sources/QcomXnuUsbDebug'/name,dirs_exist_ok=True)
for name in ['AGENTS.md','README.md']:shutil.copyfile(M/name,R/'sources/QcomXnuUsbDebug'/name)
for path in [T/'build/native-legacy-display/build-report.json',T/'.cache/qcom-usb-debug/build-report.json']:
    shutil.copyfile(path,R/'sources'/('native-build-report.json' if 'native-legacy-display' in str(path) else 'usb-build-report.json'))
for folder in ['audio-refs173','power-refs173']:shutil.copytree(C/'work'/folder,R/'references'/folder,dirs_exist_ok=True)
for p in (C/'work').glob('*173.py'):shutil.copyfile(p,R/'tests'/p.name)
for name in ['GtsBattery167.cpp','AudioProbe.cpp']:
    before=(R/'backups'/name).read_text().splitlines(True);after=(D/'package'/name).read_text().splitlines(True)
    (R/'sources'/(name+'.patch')).write_text(''.join(difflib.unified_diff(before,after,'v172/'+name,'v173/'+name)))
(R/'sources/SHA256.json').write_text(json.dumps(inv(R/'sources'),indent=2))
result=dict(version=173,passed=True,hardware_tested=False,AP_sha256=sha(tar),AP_bytes=tar.stat().st_size,kernel_sha256=files[kernel],candidate_sha256=build['candidate_sha256'],changed_payload_files=[kernel],userdata_included=False,
    tests=dict(charging_policy=40,ADC_transport=10,USB_models=28,USB_hotplug_cycles=12,packed_ARM64_groups=11,audio_diagnostics='exact read-only function,16 live reads and8 sample limit'),
    charging=dict(input='measured4.5..5.5V only; SM5440 must be inactive',current='SDP/unknown500mA; CDP/DCP capped1500mA',temperature='fuel-gauge die fallback,5..45C stop limits;500mA above40C; recovery hysteresis',full_PD_PPS=False,pack_thermistor=False),
    USB=dict(fixes=['complete hardware halt/reset before event-ring rewind','verify every endpoint command and require new host configuration/DTR','restore MUIC automatic sink D+/D- route only when VBUS and sink mode agree'],hardware_acceptance='unplug/replug pending'),
    audio=dict(status='user reports v172 remains silent; nonzero PCM and5266 DSP completions observed',v173='live PLL and input-pin activity; per-run PCM metrics; v172 audio parameters and gains preserved'),
    limitations=['No audible playback or charging/hotplug success claimed before flash','PD/PPS and SM5440 fast charging are not implemented; high/unknown VBUS refuses switching-charge takeover','Pack thermistor is not ported; die temperature fallback is not a pack measurement','check_xnu.py profile validator supports darwin22 only; Darwin23 wrapper refused; full current Darwin23 kernel compilation/link and source-matched USB archive passed'])
(R/'final-check.json').write_text(json.dumps(result,indent=2))
text=f'''# v173：基础充电恢复、USB重连修复与音频诊断

Odin AP：`F:\\Tab S9 Ultra WIFI\\out\\boot-usb-charge-v173.tar`

只含 boot.img，保留现有 userdata、应用、设置。AP SHA-256：`{result['AP_sha256']}`。

172现场：加键由用户确认生效。铃声仍无声，但日志有非零混音/PCM，DSP最终送出和完成均5266，功放ASP/AMP开关已回读。`lock=f`只是历史锁定中断，不能当成播放时实时PLL证明。173保留172音频硬件参数，增加实时状态、只读引脚活动和逐次播放PCM计数；尚未定位或宣称修好声音。

充电：原版本只读电池数据。参照Ubuntu上游恢复SM5714 Q4充电开关和限流，SDP/未知500mA，CDP/DCP上限1500mA。恢复前必须读到SM5440未运行、VBUS为4.5–5.5V；ADC设置临时开启后恢复。高压、泵运行、未知电压或I2C失败均不接管。保留硬件保护与满电终止。不配置PD/PPS、充电泵电流、浮充电压或保护阈值。

温度目前采用上游燃料计芯片温度回退，不能当成电池包热敏电阻：低于5C或达到45C暂停，40C起限500mA，并有恢复滞回。真实包温传感器尚未移植。因此这版只验收基础充电，不能宣称支持45W快充。电脑USB口500mA可能不足以抵消屏幕/GPU耗电。

USB：发现旧恢复函数只把软件event_offset清零，硬件DMA写指针仍停在原处，还忽略端点配置错误。现复用完整halt/soft-reset/事件DMA/端点配置，保留CPU日志队列，等待主机重新配置和DTR。另参照上游在外部VBUS且SM5714为sink模式时恢复MUIC自动D+/D-路径，保留OTG状态。

检查：40项充电策略、10项实际ADC函数、28项USB模型/交叉编译、12轮模拟拔插、最终包11组ARM64回归、只读有界音频诊断；旧USB源码在新增回归中确定失败，修正版通过。最终FAT84MiB/24MiB占位/boot96MiB及设备树、HAL、信任缓存、GPU资源保持172内容，payload只有内核变化。USB模块原check_xnu.py只支持Darwin22，当前Darwin23专用包装被profile校验拒绝；实际Darwin23完整内核编译、链接和最终包回归通过。

刷后先接普通5V充电器观察电量/电流，再测试电脑USB串口拔插重连，最后把音量调到中间点几次铃声。日志看GTSCHG173/GTSUSB173/GTSCLK173/GTSPINS173/GTSPCM173。实际充电、重连和听感均待刷后验证。

参考：[Ubuntu SM5714基础充电](https://github.com/agcarbajo/ubuntu-galaxy-tab-s9-ultra/blob/main/kernel/drivers/sm5714_battery.c)、[SM5440](https://github.com/agcarbajo/ubuntu-galaxy-tab-s9-ultra/blob/main/kernel/drivers/sm5440_direct.c)、[USB-PD](https://github.com/agcarbajo/ubuntu-galaxy-tab-s9-ultra/blob/main/kernel/drivers/sm5714_usbpd.c)、[DWC3](https://github.com/torvalds/linux/blob/master/drivers/usb/dwc3/gadget.c)。
'''
out=C/'outputs';out.mkdir(exist_ok=True)
fout=Path('/mnt/f/Tab S9 Ultra WIFI/out');notes=fout/'audio-usb-charge-v173-20261113';notes.mkdir(exist_ok=False)
for folder in ['sources','tests','logs','references']:shutil.copytree(R/folder,notes/folder)
for root in [out,notes]:
    (root/'v173刷机说明.md').write_text(text,encoding='utf-8-sig')
    shutil.copyfile(R/'final-check.json',root/'v173-verification.json')
shutil.copyfile(F/'manifest.json',notes/'pack-manifest.json')
for target in [out/'boot-usb-charge-v173.tar',fout/'boot-usb-charge-v173.tar']:
    assert not target.exists();shutil.copyfile(tar,target);assert sha(target)==result['AP_sha256']
(fout/'boot-usb-charge-v173.sha256').write_text(result['AP_sha256']+'  boot-usb-charge-v173.tar\n')
print('PASS173 published',result['AP_sha256'],result['AP_bytes'],flush=True)
