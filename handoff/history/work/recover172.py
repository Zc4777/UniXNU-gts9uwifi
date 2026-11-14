from pathlib import Path
import hashlib,json,shutil,tarfile,difflib
C=Path(__file__).resolve().parents[1];R=C/'work/recovery-from173';R.mkdir(exist_ok=True)
P=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-11/f-tab-s9-ultra-wifi/work/audio-asp-v172')
A=C/'work/audio-path-v173';D=Path.home()/'unixnu-work/UniXNU-gts9uwifi';M=D.parent/'QcomXnuUsbDebug'
feed=D.parent/'UniXNU/out/feeds/QcomXnuUsbDebug-f3fe1fcc'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
source=Path('/mnt/f/Tab S9 Ultra WIFI/out/boot-audio-asp-v172.tar')
expected='db6e61c86ae9b057f45d1e1d183b83da22c49221a226fe6b5aa752fca14a4ba7'
assert sha(source)==expected
with tarfile.open(source) as tar:
    assert tar.getnames()==['boot.img']
    assert tar.getmember('boot.img').size==100663296
    assert tar.extractfile('boot.img').read(8)==b'ANDROID!'
oldkernel=P/'firmware-final/payload-verified/EFI/UniXNU/Payloads/kernel.macho'
newkernel=A/'firmware-final/payload-verified/EFI/UniXNU/Payloads/kernel.macho'
marker=b'[USB] cold start: repeater'
assert marker in oldkernel.read_bytes() and marker not in newkernel.read_bytes()
backend=feed/'kernel/QcomXnuUsbDebug.c'
assert 'gts_usb_cold_start();' in backend.read_text()
diff=''.join(difflib.unified_diff(backend.read_text().splitlines(True),(M/'kernel/QcomXnuUsbDebug.c').read_text().splitlines(True),'172-used-backend','173-used-backend'))
(R/'usb-backend-source-regression.patch').write_text(diff)
restored={}
for name in ['AudioProbe.cpp','GtsBattery167.cpp']:
    target=D/'package'/name
    assert sha(target)==sha(A/'sources'/name), 'unexpected source drift: '+name
    shutil.copyfile(target,R/('withdrawn173-'+name))
    shutil.copyfile(P/'sources'/name,target)
    assert sha(target)==sha(P/'sources'/name)
    restored[name]=sha(target)
for name in ['usb/Dwc3.c','tests/test_dwc3.c']:
    target=M/name
    assert sha(target)==sha(A/'sources/QcomXnuUsbDebug'/name),name
    backup=R/('withdrawn173-'+Path(name).name);shutil.copyfile(target,backup)
    shutil.copyfile(A/'backups/usb'/name,target)
    restored[name]=sha(target)
out=C/'outputs';out.mkdir(exist_ok=True)
target=out/'boot-recovery-original-v172.tar'
if not target.exists():shutil.copyfile(source,target)
assert sha(target)==expected
record=dict(recovery_version=172,identical_to_original=True,AP_sha256=expected,AP_bytes=target.stat().st_size,userdata_included=False,
    withdrawn_version=173,hardware_report='user: no serial enumeration, stalls at Apple logo',
    USB_regression_evidence=dict(wrong_backend_sha256=sha(M/'kernel/QcomXnuUsbDebug.c'),correct_backend_sha256=sha(backend),repeater_marker_present_in_v172_binary=True,repeater_marker_missing_in_v173_binary=True,partial_cold_start_strings_remain_in_v173=True),
    Apple_logo_cause='unconfirmed: no new serial capture; withdraw charger/MUIC/ADC and audio changes together for recovery',restored_sources=restored,
    limits='172 previously booted and supplied serial; v172 audio and unplug/replug issues remain. Current recovery boot awaits user flash.')
(out/'v172-recovery-verification.json').write_text(json.dumps(record,indent=2))
text='''173 已撤回：用户实测 USB 无法枚举、启动停在白苹果。
已确认173构建显式覆盖到了缺少三星 USB 冷启动/PHY/repeater 补丁的组件副本；最终173镜像也缺少172中的repeater初始化标记。173仍保留部分旧cold-start字符串，因此不能宣称整个冷启动代码全部丢失；具体链接复用还需审计。
这是173选源回归证据。白苹果根因尚无新日志，不能把两种现象都归因于USB。
恢复：Odin AP 选择原 F:\\Tab S9 Ultra WIFI\\out\\boot-audio-asp-v172.tar，或本聊天 boot-recovery-original-v172.tar。两者SHA256完全一致。
只刷AP，不刷userdata、不清空Data。
172之前已由用户确认可进系统、加键生效；其铃声无声和USB拔插问题仍存在。本次先恢复启动和首次串口连接。
173新增充电/MUIC/ADC及音频诊断源码已备份并撤回。原173镜像保留为回归证据，不再推荐刷入。
恢复包SHA256：'''+expected+'\n'
(out/'恢复172说明.txt').write_text(text,encoding='utf-8-sig')
(Path('/mnt/f/Tab S9 Ultra WIFI/out/audio-usb-charge-v173-20261113')/'173已撤回-先恢复172.txt').write_text(text,encoding='utf-8-sig')
print('PASS original172 recovery verified and published;173 source changes withdrawn; USB backend mismatch and repeater marker omission recorded')
