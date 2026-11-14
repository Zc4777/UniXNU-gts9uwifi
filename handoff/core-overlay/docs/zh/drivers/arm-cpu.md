# ArmCpu

先按[适配流程](/zh/porting/platform)准备板级输入、修改源码、接入构建并逐步验证。

ARM64 CPU、GIC 和定时器驱动。发布 CPU、中断控制器和架构定时器。

| 仓库 | 维护者 | 范围 |
| --- | --- | --- |
| [ArmCpu](https://github.com/UniXNU/ArmCpu) | [UniXNU](https://github.com/UniXNU) | ARM64 CPU、GIC 和定时器驱动。发布 CPU、中断控制器和架构定时器。 |

## 状态

组件目录指定 ARM GICv3、ARM 通用定时器及选定的 XNU ABI。

## 构建

选定内核配方通过 `component:ArmCpu` 构建 `build/armcpu/libArmCpu.a`。启用对应内核配置，按平台适配流程核对 GIC、定时器和 PSCI 资源。


## 本地 gts9uwifi 多核启动实验（2026-11-10）

v44实机9GiB初始化、CPU1上线后在并发拉核处停止。当前工作树在启动核预配置共享SPI IPI寄存器，核心注册齐全后用单个绑定启动核的线程逐核启动并输出SMP45结果。并发门控ASan/UBSan、构建及镜像核对通过；v45实机多核/定时器/IPI仍待验证，尚不能认定v44挂死唯一根因。官方最新版本已只读比对，保留当前固定版本的参数和21H461 ABI。


本地v46实验：v45 CPU1/2初始化完成后停在CPU3。v46进一步要求IPI和定时器实际到达，并补充分段日志；主机检查通过，实机阻塞根因与修复效果待验证，3E回退不等于完成8核目标。


gts9uwifi v160 开启设备树中的 8 核（3E＋5P），采用官方 sheng 的 __ARM_AMP__/Edge 默认策略及空闲性能核接手小核工作的配置。最终包 ARM64 验证覆盖优先级桶、注册前回退及异构/同构集群矩阵，保持既有启动布局。最后一次 v158 实机仅启用 3 个小核，八核 PSCI、逐核 timer/IPI 和长期稳定性尚待刷机验证。保留 BSP 顺序启动和中断就绪条件，启动分段日志覆盖之前首个 P 核的卡点。
