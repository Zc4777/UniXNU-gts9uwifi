# UniXNU-gts9uwifi

Samsung Galaxy Tab S9 Ultra Wi-Fi（SM-X910 / gts9uwifi / SM8550-AC）的 UniXNU 实验性移植。

**2026-11-14：停止维护，保存当前源码供接手者参考。当前版本存在未解决故障，不是稳定发行版。**

最后构建为 v205。用户报告刷入后无法进入 Odin 下载模式，仍能通过按键使屏幕变黑或震动。USB 硬件是否故障、是否与 v205 有因果关系，均未确认；之后没有继续修复、构建或刷写。

| 功能 | 已有进展与实际限制 |
| --- | --- |
| 引导、UFS、系统桌面 | 早前版本已在真机进入 iPadOS 17.7.11（21H461）桌面；不能据此证明最后版本可启动 |
| 显示、触摸、音量键 | 真机已有显示与触摸交互、音量键输入；动画流畅度仍有问题 |
| Wi-Fi | 已实测扫描、关联和 DHCP；设置面板已出现，用户曾确认连接与路由器端外网请求。仍有扫描、网络就绪慢及 Safari 页面问题记录 |
| GPU | Adreno 740 / Metal / Turnip 已接入部分系统进程；不代表全部应用使用 GPU。仍有首次动画卡顿、启动抢占超时和部分版本的 SMMU 故障记录 |
| 充电、发热 | 供电不足、负载大时退出充电及高功耗问题未解决，不能标记为充电正常 |
| 喇叭 | 有板级音频代码与初始化记录；用户仍报告铃声无声，未完成验证 |
| USB 串口 | 早前可持续采集，但拔插重连不可靠；最新无法进入下载模式的报告尚未定位 |

## 接手入口

- [交接说明与未解决问题](handoff/HANDOFF.md)
- [构建记录、依赖恢复与缺失输入](handoff/BUILDING.md)
- [源码版本和本地模块清单](handoff/sources.json)
- [需自行提供的厂商固件输入](handoff/private-inputs.json)
- [历史阶段记录](handoff/history/work/SESSION_NOTES.md)
- [停止维护前的旧 README](docs/README-before-handoff.md)（保留历史，不能代表当前状态）

仓库根目录保存板级配置、驱动和内核补丁。`handoff/modules/` 保存构建实际使用的本地组件源码快照，`handoff/core-overlay/` 保存 UniXNU 核心的本地文件改动，`handoff/history/` 保存历史构建、适配和打包脚本，`handoff/reports/` 保存版本说明与构建清单。快照保留原组件许可证。

这是源码交接，不包含 Apple 系统镜像、SDK、用户数据、凭据或可直接刷写的 AP。原始设备固件及部分生成头文件需自行准备。历史脚本依赖原工作区布局与旧版构建中间产物，尚未完成从空环境重建的验证。

最后本地 AP：`boot-wifi-driver-v205.tar`，SHA-256：

```text
7e60b771f6e72964c2937693a101283595ff01e77af9fb236a3ceea0482db5d0
```

该校验值仅标识历史产物，不表示可用或推荐刷入。

## 上游与许可证

- [UniXNU](https://github.com/UniXNU/UniXNU)
- [UniXNU SM8550 公共平台](https://github.com/UniXNU/UniXNU-sm8550-common)
- [sheng 参考设备](https://github.com/UniXNU/UniXNU-sheng)
- [同机 Ubuntu 移植参考](https://github.com/agcarbajo/ubuntu-galaxy-tab-s9-ultra)

板级工程原许可证见 [LICENSE](LICENSE)。第三方组件、历史补丁和源文件沿用各自许可证及版权声明；不得将本仓库的顶层许可证视为对所有第三方文件的重新授权。
