# v177：GPU GMU 固件存储修复与 Wi-Fi 启动检查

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

AP SHA256：ffdd7f7ec53c0830b01942e1e64c26aa83cbd70a54b16a151904b9fb68fb711f
AP 大小：100669440 bytes
