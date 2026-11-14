from pathlib import Path
import hashlib,json,shutil,tarfile
C=Path(__file__).resolve().parents[1];R=C/'work/wifi178';D=Path.home()/'unixnu-work/UniXNU-gts9uwifi';O=C/'outputs';dest=Path('/mnt/f/Tab S9 Ultra WIFI/out');ap=R/'firmware-layout92-ready/boot-clockfix-candidate.tar';name='boot-wifi-mhi-v178.tar'
assert json.loads((R/'kernel/build-success.json').read_text())['exit']==0
with tarfile.open(ap) as tf:assert tf.getnames()==['boot.img']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
digest=sha(ap);baseline=json.loads((R/'baseline.json').read_text())['files'];changed=[n for n,h in baseline.items() if sha(D/n)!=h]
assert set(changed)=={'package/WifiProbe.cpp','scripts/build-gts-legacy-display.py'},changed
record=dict(version=178,base=177,AP_sha256=digest,AP_bytes=ap.stat().st_size,hardware_tested=False,userdata_included=False,changed_existing_sources=changed,GPU_sources_unchanged=True,USB_and_charging_sources_unchanged=True,build_succeeded=True,AP_members=['boot.img'],boot_partition_MiB=96,internal_FAT_MiB=92,leading_gap_MiB=24,full_offline_regression_repeated=False,workflow='User requested build/package then direct physical testing; do not wait for repeated full offline suites.',wifi='private native4K DMA and fault IRQs, verified official firmware, MHI/QRTR/QMI through pinned Ath12kWifi, diagnostic scan; no OS network interface yet')
(R/'verification.json').write_text(json.dumps(record,indent=2));shutil.copyfile(R/'verification.json',O/'v178-build-package.json')
for target in [O/name,dest/name]:
 assert not target.exists(),target;shutil.copyfile(ap,target)
(O/'boot-wifi-mhi-v178.sha256').write_text(digest+'  '+name+'\n')
text=f'''# v178 Wi-Fi 固件启动测试包

Odin AP 选择 boot-wifi-mhi-v178.tar。只含 boot.img，继续使用现有 userdata。

新增 WLAN 固件超出原 84MiB FAT 的剩余容量，本候选将内部 FAT 扩到 92MiB，保留原 24MiB 前置间隙；最终 boot.img 仍为 96MiB，不改变分区大小。旧 84MiB 模板保持不变，打包器按实际新长度更新 Android 头及校验值。新布局随本版一起做真机验证。

v177 串口已确认 GPU 固件校验、三组渲染结果及桌面呈现恢复，IOAcceleratorES=1，桌面持续 frames 增长且 failures=0。v178 保留这些 GPU 源码。

本版首次接入 Wi-Fi 独立 DMA、故障中断、完整哈希验证后的官方 WLAN 固件，以及 Ath12kWifi 的 MHI/QRTR/QMI 启动。无线就绪后请求一次诊断扫描。尚未接通系统 Wi-Fi 网络接口和连接认证，联网成功仍待后续。

DMA 只映射 SID 0x1401 的私有 128MiB 空间，拒绝重复/掩码路由和保留上下文；启用前逐页读取真实 CPU 缓存属性。没有借用 UFS DMA 或重置全局 SMMU。发生故障会停端点、保留资源和日志，不自动复位重放。

官方固件来源及精确哈希见 v178-WiFi固件来源.json，许可见 v178-WiFi-firmware-Notice.txt。board.bin 完整提取自官方 board-2 的 chip2/board255/subsystem17cb:1107 条目，保留 ELF 包装；未混用三星 HMT2 BDF。

按用户要求，本轮完成必要编译和打包后直接提供真机测试包，不等待重复的整套离线回归。之前已运行的模型测试仅表示软件结果，不表示平板 Wi-Fi 已可用。新包尚未刷机验证。

刷后保留串口线连接，进入桌面等约 30–60 秒，检查 GTSWIFI178 的 firmware verified、dma-cache、dma-ready、module-start-result、radio-ready、scan-done；失败点会记录 stopped/reason。GPU 继续检查 GTSGMU177 verified=1 与桌面 frames/failures。

SHA256：{digest}
大小：{ap.stat().st_size} bytes
'''
(O/'v178说明.md').write_text(text,encoding='utf-8-sig');(D/'docs/178-wifi-mhi.md').write_text(text);shutil.copyfile(R/'firmware/manifest.json',O/'v178-WiFi固件来源.json');shutil.copyfile(R/'firmware/Notice.txt',O/'v178-WiFi-firmware-Notice.txt')
notes=dest/'wifi-mhi-v178-20261113';notes.mkdir(exist_ok=False)
for n in ['v178说明.md','v178-build-package.json','v178-WiFi固件来源.json','v178-WiFi-firmware-Notice.txt']:shutil.copyfile(O/n,notes/n)
print('PUBLISHED178',name,digest,ap.stat().st_size,flush=True)
