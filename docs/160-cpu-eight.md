gts9uwifi v160 开启设备树中的 8 核（3E＋5P），采用官方 sheng 的 __ARM_AMP__/Edge 默认策略及空闲性能核接手小核工作的配置。最终包 ARM64 验证覆盖优先级桶、注册前回退及异构/同构集群矩阵，保持既有启动布局。最后一次 v158 实机仅启用 3 个小核，八核 PSCI、逐核 timer/IPI 和长期稳定性尚待刷机验证。保留 BSP 顺序启动和中断就绪条件，启动分段日志覆盖之前首个 P 核的卡点。

v160 八核与大小核调度修复
Odin AP 选择 boot-cpu-eight-v160.tar，只含 boot.img。保留当前 Data，跳过 PREPARE 和双清。可回退已验证能启动的 v158。
大小 100669440 字节。
SHA-256 73207545d3c891148704267ae0bf1f409cf9fa41f4e350a1a682042382395e07

当前 v158 日志只显示 CPU0..2 在线，启动参数 cpus=3。硬件拓扑一直包含 8 核；旧内核虽然设置两个逻辑集群，但 BCM2837 编译配置缺少 __ARM_AMP__，因此没有使用跨集群 Edge 调度。旧 v45 的日志停在启动 CPU3，尚未证明唯一根因。

本版将正式配置改为 cpus=8，采用官方 UniXNU-sheng 的 AMP/Edge 补丁（来源及哈希见 references/provenance.json）。固定优先级、UI、用户主动和默认任务优先 P 集群，utility/background 优先启动 E 集群；尚未注册 P pset 时回退启动集群；空闲 P 允许接手 E 工作。保持已验证的 PSCI、GIC、SPI IPI 和逐核启动流程，新增 CPU 启动锁、线程、IPC、供电到 cpu_start 之间的分段日志。

最终包 ARM64 代码验证通过：六个优先级桶 [P,P,P,P,E,E]，P pset 不存在时回退，纯 E 拓扑回退，异构/同构集群矩阵。GPU 提交、增量安装、信任缓存和截图回调回归通过。这些是代码/打包验证，不能代替实机 CPU_ON、定时器与 IPI 验证。

刷后应看到 CPU1..7 的 SMP46 live 各 ready=1（ipi/timer 非零），各自 PSCI 返回 0，最后 SMP45 complete all=1 secondary_running=7 expected=7。在看到这些日志前，不能宣称已完成八核实机验证。全部上线表示可参与调度，空闲时不要求持续 100% 占用。

包含此前未交付的 v159 缩放缓存刷新和实机截图回调修正，保留 v158 GPU/壁纸组件。没有实机证明缩放/壁纸白屏问题已解决。相对已刷 v158 的 FAT 文件只有内核和 cpus=8 配置发生变化；UEFI、ADT、Data seed、GPU 插件与信任缓存保持字节一致。固定 84MiB FAT / 96MiB boot / 24MiB 连续填充布局已核对。
