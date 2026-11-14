from pathlib import Path
import shutil,json,hashlib,difflib,re
C=Path(__file__).resolve().parents[1];R=C/'work/wifi176';D=Path.home()/'unixnu-work/UniXNU-gts9uwifi';O=C/'outputs';dest=Path('/mnt/f/Tab S9 Ultra WIFI/out');notes=dest/'wifi-pcie-v176-20261113';v=json.loads((R/'verification.json').read_text());tar=R/'firmware-final/boot-clockfix-candidate.tar'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(tar)==v['AP_sha256']
text=f'''# v176：三星 Wi-Fi 上电与 PCIe 探测候选

基线v175，设备SM-X910，系统iPadOS17.7.11/21H461。尚未刷机实测。

Odin只刷AP：boot-wifi-pcie-v176.tar。仅含boot.img，保留userdata，不需要格式化Data。

本版已经把锁定版本Ath12kWifi的125个生产对象链接进内核，13项XNU导入全部满足，没有重复定义。芯片运行入口暂不启动；当前首先验证三星的上电与PCIe链路。

新增路径：进入桌面初始化后，工作线程等待20秒，再保持WLAN_EN/PERST低电平，确认PMK8550睡眠时钟，向现有ADSP/AOP线程提交电源任务。该任务在ADSP完成电源接管后，串行发送13条三星WLAN PDC消息，通过已有TCS1所有者配置7路WCN电源及SN7带宽，逐笔等待真实完成。没有另开一个QMP邮箱所有者，也不修改全局SMMU。之后按SM8550的时钟、PHY和复位时序训练PCIe0，读取端点ID，要求0x110717cb。

现阶段没有无线端点DMA、没有MHI固件下载、没有扫描或系统网络接口，因此设置里还不能联网。发现异常电压历史、资源缺失、邮箱/电源完成超时或PCIe链路失败时，停止后续步骤并保持无线芯片复位；超时事务不强行清除重放。

v175的充电源码及完整USB组件逐项哈希保持一致。UFS源码、旧Wi-Fi DMA开关均未改；音频路由、功放、GPU、触摸和系统原始可执行代码保持基线。ADSP文件新增受工作请求控制的共享电源任务，音频正常启动路径仍保留。

已通过：28项真实owner函数电源模型案例、5项实际PCIe探测流程案例，ASan/UBSan；全内核链接；最终包ARM64电量、音频、信任、Data安装4组回归；Ath12kWifi生产对象/导入审计和payload资源范围检查。模型不是平板实测。

刷后保持电脑线连接，不用先拔插；等进桌面后约20–60秒。我看GTSWIFI176日志中的rail、noc、power-result、stage、phy、dbg和endpoint。成功第一关应出现endpoint=110717cb。拿到这个证据后再接私有DMA、固件和21H461的网络接口。可以通过gts-wifi=0禁用本次硬件探测，但本包默认启用。

AP SHA256：{v['AP_sha256']}
AP大小：{v['AP_bytes']} bytes

上游锁定：Ath12kWifi 5f7f5a8a9f02f7ab45ed10a2f226e348c519a838；UniXNU-sheng 1108068537d5396edb2c63b2f8c6f5b97b0a4bbc；Ubuntu三星板级资料ab3240123ce64f9be08f5e225cd27f53835d0589。Linux依赖458c6079fc1d41d564c37679c8ace02cd83ee817，使用原组件source-lock校验。
'''
for n in ['WifiProbe.cpp','WifiPcieTables.h','BootResetCore.h','GtsWifiPower176.h','AdspProbe.cpp','GtsLegacyDisplay.cpp']:shutil.copyfile(D/'package'/n,R/'sources'/n)
for n in ['build-ath12k-wifi.py','build-gts-legacy-display.py']:shutil.copyfile(D/'scripts'/n,R/'sources'/n)
for n in ['board.toml','feeds.toml']:shutil.copyfile(D/n,R/'sources'/n)
for n in ['package/AdspProbe.cpp','package/WifiProbe.cpp','package/GtsLegacyDisplay.cpp','scripts/build-gts-legacy-display.py','board.toml','feeds.toml']:
    a=R/'backups'/n;b=D/n
    (R/'sources'/(n.replace('/','_')+'.patch')).write_text(''.join(difflib.unified_diff(a.read_text().splitlines(True),b.read_text().splitlines(True),'175/'+n,'176/'+n)))
shutil.copyfile(D.parent/'Ath12kWifi/out/source-identity.json',R/'sources/ath12k-source-identity.json')
shutil.copyfile(D.parent/'Ath12kWifi/.source-revision.json',R/'sources/ath12k-revision.json')
notes.mkdir(exist_ok=False)
for folder in ['sources','tests']:shutil.copytree(R/folder,notes/folder)
for n in ['baseline.json','verification.json']:shutil.copyfile(R/n,notes/n)
for root in [O,notes]:
    (root/'v176说明.md').write_text(text,encoding='utf-8-sig');shutil.copyfile(R/'verification.json',root/'v176-verification.json')
for p in [O/'boot-wifi-pcie-v176.tar',dest/'boot-wifi-pcie-v176.tar']:
    assert not p.exists();shutil.copyfile(tar,p);assert sha(p)==v['AP_sha256']
(O/'boot-wifi-pcie-v176.sha256').write_text(v['AP_sha256']+'  boot-wifi-pcie-v176.tar\n')
(D/'docs/176-wifi-pcie.md').write_text(text)
p=D/'porting.toml';s=p.read_text();a=s.index('[[area]]\nid = "network"') if '[[area]]\nid = "network"' in s else s.index('id = "network"')-len('[[area]]\n');z=s.index('[[area]]',a+len('[[area]]'))
s=s[:a]+'''[[area]]
id = "network"
status = "planned"
components = ["Ath12kWifi"]
paths = ["package/WifiProbe.cpp", "package/GtsWifiPower176.h", "package/AdspProbe.cpp", "scripts/build-ath12k-wifi.py", "docs/176-wifi-pcie.md"]
inputs = ["SM-X910 WCN7850 on SM8550 PCIe0, expected endpoint 17cb:1107; Ubuntu board data pinned at ab3240123ce64f9be08f5e225cd27f53835d0589."]
configuration = ["Ath12kWifi 5f7f5a8a9f02f7ab45ed10a2f226e348c519a838 selected and linked; gts-wifi controls the initial power/PCIe probe, enabled by default."]
procedure = ["Build with the recorded local component overrides; flash boot only and collect GTSWIFI176 serial rows before enabling endpoint DMA."]
findings = ["125 production objects compile and link against iPadOS17 ARM64 with 13 satisfied XNU imports and no duplicates.", "WLAN PDC and regulator requests run on the existing ADSP/AOP owner; 28 owner and 5 PCIe flow host cases pass."]
completion = ["Scanning, association, DHCP and sustained bidirectional traffic pass using device-specific firmware and calibration."]
limits = ["Physical PCIe identity remains unverified. Endpoint DMA, firmware download and the OS wireless interface are not enabled."]
next_action = ["Collect the v176 hardware probe; verify 0x110717cb before implementing private DMA and firmware startup."]
evidence = ["docs/176-wifi-pcie.md"]

'''+s[z:];p.write_text(s)
print('PUBLISHED176',v['AP_sha256'],v['AP_bytes'],flush=True)
