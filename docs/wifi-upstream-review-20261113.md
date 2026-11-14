# SM-X910 Wi-Fi 移植核对

核对日期：2026-11-13。当前设备系统为 iPadOS 17.7.11 / 21H461。本次为源码审查，未在平板运行 Wi-Fi 驱动。

## 已有可复用实现

UniXNU 有正式的 [Wi-Fi 移植文档](https://github.com/UniXNU/UniXNU/blob/7d85ede80092050f4d87f72ac7229bb605ce07fb/docs/porting/network.md)、[Ath12kWifi 组件](https://github.com/UniXNU/Ath12kWifi/tree/5f7f5a8a9f02f7ab45ed10a2f226e348c519a838)和 sheng 的 [WifiProbe.cpp](https://github.com/UniXNU/UniXNU-sheng/blob/1108068537d5396edb2c63b2f8c6f5b97b0a4bbc/package/WifiProbe.cpp)、[WifiNet.cpp](https://github.com/UniXNU/UniXNU-sheng/blob/1108068537d5396edb2c63b2f8c6f5b97b0a4bbc/package/WifiNet.cpp)。

组件已经包含 ath12k、mac80211、cfg80211、MHI、QRTR/QMI 和 WPA 认证接入。板级需提供电源、PCIe、BAR、MSI、DMA、固件和系统网络接口。不能只加一个开机参数就获得 Wi-Fi。

sheng 和三星 X910 都使用 SM8550 PCIe0、WCN7850 / 17cb:1107；其 WLAN_EN GPIO80、PERST GPIO94、WAKE GPIO96 也有相同来源记录。因此它是可复用的接入起点。当前 gts9uwifi 的组件清单和实际构建没有选中 Ath12kWifi，也未链接 WifiProbe/WifiNet。

## Ubuntu 中值得移植的板级修复

依据锁定提交 [ab3240123ce64f9be08f5e225cd27f53835d0589](https://github.com/agcarbajo/ubuntu-galaxy-tab-s9-ultra/tree/ab3240123ce64f9be08f5e225cd27f53835d0589)。

| 环节 | Ubuntu 修复或配置 | 对 UniXNU 的意义 |
| --- | --- | --- |
| AOP 供电握手 | 通过 QMP 发送三星 WLAN PDC 初始化表，包含 RF 电源投票和 BB PDC enable | 必须在首次 WLAN 上电前实现；仅打开 PCIe 时钟不能替代 |
| 冷复位 | 先拉低 WLAN_EN，等待 5–10ms，再执行电源、时钟、WLAN_EN 顺序 | 避免引导程序残留高电平而内部 PMU 未完成时序 |
| 电源参数 | DTS 指定本板的 smpg5、smpg2、smpe4、smpg4、smpg6、ldob15，并有额外 vddio1p2 依赖 | 不可直接套用 sheng 的旧电压表；逐项核对 RPMh mode / voltage / enable |
| 休眠恢复 | 睡前解绑 ath12k，系统恢复后重绑，绕过 MHI 同步上电卡住 | 证明该板存在独立恢复问题；Linux 脚本不能直接搬到 XNU，要实现对应生命周期 |
| MAC 身份 | 只读 EFS wifi/.mac.info 和 .mac.cob，核验一致后用于网络身份 | 保留本机身份；不写 EFS，不用其他机器的校准数据 |

主要源码：[冷复位及 AOP 补丁](https://github.com/agcarbajo/ubuntu-galaxy-tab-s9-ultra/blob/ab3240123ce64f9be08f5e225cd27f53835d0589/kernel/patches/wcn7850-pwrseq-cold-reset-aop.patch)、[三星 DTS](https://github.com/agcarbajo/ubuntu-galaxy-tab-s9-ultra/blob/ab3240123ce64f9be08f5e225cd27f53835d0589/kernel/dts/sm8550-samsung-gts9uwifi.dts)、[休眠脚本](https://github.com/agcarbajo/ubuntu-galaxy-tab-s9-ultra/blob/ab3240123ce64f9be08f5e225cd27f53835d0589/packaging/ubuntu-gts9u-device/usr/lib/systemd/system-sleep/ubuntu-gts9u-ath12k-sleep)。

对照本次下载的 [Linux 电源时序上游](https://github.com/torvalds/linux/blob/7e1392a42ea288d70a266f6553fe06f57f8647ea/drivers/power/sequencing/pwrseq-qcom-wcn.c)，未包含上述 cold_reset_wlan / WLAN PDC 扩展。它们仍需作为三星板级适配保留，不能认为更新通用 ath12k 就自动解决。

## 接入顺序与待验证项

1. 复用 UniXNU 板级回调，按三星资料实现电源/PDC/复位，先验证 PCIe endpoint 17cb:1107。
2. 验证私有 DMA 映射、缓存同步和 MSI 到达，再启动 MHI 与固件。不得沿用其他板的 DMA 地址或校准数据。
3. 准备本板 firmware / board data / MAC 清单及哈希，验证 QRTR/QMI 服务和扫描结果。
4. 对齐当前 21H461 的 Apple80211 / 网络 ABI，链接 WifiNet 和认证服务，检查签名、信任与 launchd 配置。
5. 分别验证扫描、WPA2 关联、DHCP、双向流量、断线重连和休眠恢复。

最新上游文档的用户态集成主要描述 24A446；这台机器是 21H461，需要验证 ABI 和启动条件。当前尚未核验本板固件/校准清单，也没有真机 PCIe、DMA、扫描和联网结果。v175 不启用 Wi-Fi，避免给 USB/充电修复引入额外启动依赖。
