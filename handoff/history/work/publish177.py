from pathlib import Path
import hashlib,json,shutil,difflib,zipfile
C=Path(__file__).resolve().parents[1];R=C/'work/wifi-gpu177';D=Path.home()/'unixnu-work/UniXNU-gts9uwifi';O=C/'outputs';dest=Path('/mnt/f/Tab S9 Ultra WIFI/out');tar=R/'firmware-final/boot-clockfix-candidate.tar';v=json.loads((R/'verification.json').read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(tar)==v['AP_sha256'];assert json.loads((R/'tests/gpu177-packed-arm64.json').read_text())['passed']
for name in ['gmu177','wifi-pcie177']:assert json.loads((R/f'tests/{name}.json').read_text())['passed']
notes=f'''# v177：GPU GMU 固件存储修复与 Wi-Fi 启动检查

设备 SM-X910，基线 v176，iPadOS 17.7.11 / 21H461。此候选尚未刷机实测。

Odin AP 选择 `boot-gpu-wifi-preflight-v177.tar`。包内只有 boot.img，继续使用现有 userdata；本次不需要格式化 Data。

## GPU 证据与改动

v176 串口中，GTSSTART74 preflight-status=2、GTSSHARED77 refused=canonical-firmware-not-validated，后续 IOAcceleratorES present=0。Wi-Fi 的供电工作在该失败之后才开始，现有日志不能证明 Wi-Fi 电源导致 GPU 失效。

最终 v176 包内的 GMU 66844 字节及预期 SHA256 都正确，离线执行最终 ARM64 哈希也正确；故障发生在真机的固件预检，具体的内存异常机制尚未确定。

v177 沿用此前 SQE87 已采用的保存方式：将 GMU 的规范十六进制内容放入独立、页对齐、文件支持的 __DATA,__gts_gmu177 段，启动时解码到单独的长期持有内存。先验证完整 SHA256，再执行原有 15 个 GMU 块、板级电源表与 HFI 命令预检，全部通过才发布有效固件。任何无效字符、字节变更、资源缺失或分配失败均拒绝发布。没有跳过校验，没有换 GMU 固件版本。

GMU SHA256：1a2a419c39046d3141fc5fed5aa7f971de2db40cc7a1d89693c3e26fad64dd98

## Wi-Fi 与 Ubuntu 参考

已使用 agcarbajo/ubuntu-galaxy-tab-s9-ultra 的 Samsung X910 设备树和 WLAN 电源补丁，锁定 ab3240123ce64f9be08f5e225cd27f53835d0589。v176 真机已确认：13 条 PDC 消息、7 路电源及 SN7 请求通过，PCIe 链路到达 L0，端点 0x110717cb（17cb:1107）。Ath12kWifi 125 个生产对象已链接，13 个 XNU 导入全部满足。

v177 继续在启动约 20 秒后读取 apps SMMU 的 SID 0x1401 匹配、空闲上下文及其保留状态，然后配置端点的内存 BAR，读取 MHI/BHI 版本、执行环境与状态。SMMU 全程只读，根端口和端点的 bus mastering 均保持关闭。这样可以取得实际 DMA 资源与固件启动前状态，再实现故障中断和 DMA 所有权。工作区中的 DMA 草稿尚未编译进本包。

已从官方 CodeLinaro ath12k-firmware 获取 HMT.1.1.c7-00108 的 amss、m3 及官方 board-2；三个 SHA256 与 UniXNU-sheng 的固件清单逐项一致。Ubuntu 文档指出 Samsung HMT.2.0 BDF 与官方 HMT.1.1 amss 的组合会导致 MHI RDDM，QRD BDF 的 ELF 包装应保留。本包尚未加载 WLAN 固件，未混入 Samsung HMT2 BDF。

Wi-Fi 仍待独立 DMA/故障处理、固件运行、系统网络接口、扫描与联网验证；当前设置里还不能据此认定无线已可用。

参考：
- https://github.com/agcarbajo/ubuntu-galaxy-tab-s9-ultra/blob/ab3240123ce64f9be08f5e225cd27f53835d0589/kernel/dts/sm8550-samsung-gts9uwifi.dts
- https://github.com/agcarbajo/ubuntu-galaxy-tab-s9-ultra/blob/ab3240123ce64f9be08f5e225cd27f53835d0589/docs/development-notes.md#wi-fi-and-bluetooth
- https://github.com/agcarbajo/ubuntu-galaxy-tab-s9-ultra/blob/ab3240123ce64f9be08f5e225cd27f53835d0589/scripts/stage-release-firmware.py
- https://github.com/UniXNU/UniXNU/blob/main/docs/porting/network.md

## 验证及刷后检查点

已通过：完整内核编译；主机 ASan/UBSan 下的 8 个新增解码拒绝案例、24 个原预检负例及 66844 个解析截断范围；27 个 Wi-Fi BAR/PCIe 用例；最终 AP 内实际 ARM64 的 9 个解码与 7 个完整启动/发布控制；电量、音频、信任与 Data 安装 4 组 ARM64 回归。软件验证不等于真机加速或无线联网成功。

包内仅 kernel.macho 资源变化，原始系统可执行代码哈希不变，v175 USB 与充电组件逐项哈希不变。音频、电量、触摸、UFS 源码保持 v176。没有 userdata 镜像。

刷后保留电脑线连接，进入桌面后等待约 30–60 秒。GPU 应先观察 GTSGMU177 decode=0 verified=1 bytes=66844、GTSSTART74 preflight-status=0 blocks=15，再检查 GPU 启动、提交与 IOAcceleratorES 日志；仅有解码成功仍不等于加速恢复。Wi-Fi 新检查点以 GTSWIFI177 开头，包括 smmu-readonly、dma-inventory、bar、execution-env。

AP SHA256：{v['AP_sha256']}
AP 大小：{v['AP_bytes']} bytes
'''
for n in ['build-gts-legacy-display.py','build-gts-gmu-context72.py']:shutil.copyfile(D/'scripts'/n,R/'sources'/n)
for n in v['changed_existing_sources']:
 a=R/'backups'/n;b=D/n
 if a.exists():(R/'sources'/(n.replace('/','_')+'.patch')).write_text(''.join(difflib.unified_diff(a.read_text().splitlines(True),b.read_text().splitlines(True),'176/'+n,'177/'+n)))
(O/'v177说明.md').write_text(notes,encoding='utf-8-sig');(D/'docs/177-gpu-wifi-preflight.md').write_text(notes)
shutil.copyfile(R/'verification.json',O/'v177-verification.json');shutil.copyfile(R/'tests/gpu177-packed-arm64.json',O/'v177-GPU-ARM64验证.json');shutil.copyfile(R/'tests/official-firmware.json',O/'v177-WiFi固件来源.json')
name='boot-gpu-wifi-preflight-v177.tar'
for p in [O/name,dest/name]:
 assert not p.exists(),p;shutil.copyfile(tar,p);assert sha(p)==v['AP_sha256']
(O/'boot-gpu-wifi-preflight-v177.sha256').write_text(v['AP_sha256']+'  '+name+'\n')
zipPath=O/'v177-sources-tests.zip';assert not zipPath.exists()
with zipfile.ZipFile(zipPath,'w',zipfile.ZIP_DEFLATED) as z:
 for folder in ['sources','tests']:
  for p in (R/folder).rglob('*'):
   if p.is_file() and p.suffix in ['.h','.cpp','.py','.json','.patch','.log']:z.write(p,str(p.relative_to(R)))
 for n in ['stage177.py','test177.py','test-gpu177-arm64.py','build177.py','pack177.py','verify177.py','publish177.py']:z.write(C/'work'/n,'tools/'+n)
 for n in ['baseline.json','verification.json']:z.write(R/n,n)
 z.write(O/'v177说明.md','v177说明.md')
package=dest/'gpu-wifi-preflight-v177-20261113';package.mkdir(exist_ok=False)
for n in ['v177说明.md','v177-verification.json','v177-GPU-ARM64验证.json','v177-WiFi固件来源.json','v177-sources-tests.zip']:shutil.copyfile(O/n,package/n)
# Keep board status honest: the identity is now physically confirmed, while
# networking remains planned until scan/join/traffic evidence exists.
p=D/'porting.toml';s=p.read_text();s=s.replace('Physical PCIe identity remains unverified. Endpoint DMA, firmware download and the OS wireless interface are not enabled.','v176 physically confirmed WCN7850 endpoint 0x110717cb. v177 adds memory-only BHI/MHI inspection and read-only SMMU inventory. Endpoint DMA, firmware download and the OS wireless interface are not enabled.').replace('Collect the v176 hardware probe; verify 0x110717cb before implementing private DMA and firmware startup.','Verify v177 GPU recovery and capture GTSWIFI177 DMA resource/MHI observations before private DMA and firmware startup.');p.write_text(s)
print('PUBLISHED177',name,v['AP_sha256'],v['AP_bytes'],flush=True)
