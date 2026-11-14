from pathlib import Path
import shutil,json,hashlib
C=Path(__file__).resolve().parents[1];R=C/'work/fix175';O=C/'outputs';D=Path.home()/'unixnu-work/UniXNU-gts9uwifi';dest=Path('/mnt/f/Tab S9 Ultra WIFI/out');notes=dest/'usb-charge-v175-20261113';record=json.loads((R/'verification.json').read_text());tar=R/'firmware-final/boot-clockfix-candidate.tar'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(tar)==record['AP_sha256'] and not record['userdata_included']
text=f'''# v175 USB 重连与基础充电修复候选

基于172/174已能启动的版本，目标SM-X910，iPadOS17.7.11/21H461。尚未刷机实测。

Odin AP：boot-usb-charge-v175.tar。包内只有boot.img；保留刚恢复好的userdata，无需刷userdata或清Data。

USB：从172实际带三星冷启动/PHY/repeater补丁的源码复制出独立组件后修复。出错时先停DMA并软复位，再重建事件环和端点，检查命令结果；保留待发日志，要求电脑重新配置串口。恢复失败每秒重试，取消64次终身预算，不因暂时失联永久退出worker。正常断开/连接事件仍走原协议路径。本次没有强制重置板级PHY或修改全局SMMU。

充电：读取SM5714 Type-C CC电流广告，连续两次确认1.5A/3A后提高5V输入限流；普通SDP/未知仍500mA，CDP1500mA，DCP1800mA。每秒采样，每次最多升250mA，欠压退让。按上游恢复残留USB/OTG手动路由到自动BC1.2识别，保留其他配件路由。电池侧电流最多2100mA，保留低压/高压/泵占用和温度限制。图标按硬件CHG_ON报告，日志继续独立记录净电流，不能用图标代替实际充入判断。

开机60秒后启用充电策略。此次没有PD/PPS协商，不能承诺充电器的标称快充功率；保留的高压合同不会被当成普通5V强行接管。温度仍为燃料计芯片温度的保守回退，真实电池包温尚未接入。

验收：先保持电脑线启动，确认串口和桌面；启动60秒后查看GTSCHG175的cc/source/target-ma/fast-ma/vbus-mv与GTSBAT167。再验证同一电脑端口拔插能重新出现串口。用安克充电器验证静置及滑动负载下电量趋势；充电图标持续显示仍需结合正向净电流/容量增长确认。没有电脑串口时不宣称已采到充电器实时电流。

已通过：287项充电策略案例、10项实际ADC传输案例、28项USB模型/交叉编译检查、源代码worker105次恢复尝试、最终包4组ARM64检查，以及实际Darwin23六个单元各开关一次的12项编译/USB符号解析检查。全内核链接和AP封装成功。

通用pristine补丁往返夹具无法直接套用本板pexpert前置改动，已改用实际已适配的Darwin23源码编译开关和归档解析验证。没有改动本次使用的XNU补丁。

范围核对：设备原有源码只有GtsBattery167.cpp变化，新增GtsCharge175.h；USB只改Dwc3.c和QcomXnuUsbDebug.c，另有模型夹具修正。音频、GPU、触摸、按键和原始系统可执行代码哈希保持基线；最终payload只有kernel.macho变化。Wi-Fi本包未启用，移植对照见WiFi移植核对.md。

AP SHA256：{record['AP_sha256']}
大小：{record['AP_bytes']} bytes

参考锁定版本、源码差异和验证JSON一并保存在usb-charge-v175-20261113目录。编译成功、模型通过与真机验收分别记录。
'''
notes.mkdir(exist_ok=False)
for folder in ['sources','tests']:shutil.copytree(R/folder,notes/folder)
for n in ['baseline.json','verification.json']:shutil.copyfile(R/n,notes/n)
for root in [O,notes]:
    (root/'v175说明.md').write_text(text,encoding='utf-8-sig');shutil.copyfile(R/'verification.json',root/'v175-verification.json')
shutil.copyfile(O/'WiFi移植核对.md',notes/'WiFi移植核对.md')
shutil.copyfile(R/'refs/revisions.json',notes/'ubuntu-revisions.json');shutil.copyfile(R/'refs/wifi-upstream-revisions.json',notes/'wifi-upstream-revisions.json')
for p in [O/'boot-usb-charge-v175.tar',dest/'boot-usb-charge-v175.tar']:
    assert not p.exists();shutil.copyfile(tar,p);assert sha(p)==record['AP_sha256']
(O/'boot-usb-charge-v175.sha256').write_text(record['AP_sha256']+'  boot-usb-charge-v175.tar\n')
(D/'docs/175-usb-charge.md').write_text(text)
shutil.copyfile(O/'WiFi移植核对.md',D/'docs/wifi-upstream-review-20261113.md')
print('PUBLISHED175',record['AP_sha256'],record['AP_bytes'],flush=True)
