gts9uwifi v161 采用上游 AdrenoMetal f72c5d6729 的 sysmem,nocb BGRA 兼容策略，未更新 resident Mesa。对系统 WC BO，每次提交逐页核对不可缓存属性后才跳过重复整块维护；任一页变回缓存或失信仍维护。IB 头诊断改为 gpu-audit=1 开启。最终包 ARM64 策略及回归验证通过。v160 实机确认八核及逐核 timer/IPI，v161 的颜色和延迟改善仍待实机。

v161 红蓝反转与提交延迟修复
Odin AP 选择 boot-gpu-colour-latency-v161.tar，只含 boot.img。保留 Data，跳过 PREPARE 和双清。可回退 v160。
大小 100669440 字节。
SHA-256 5fda354c306f6275caae92375363b1e3cb98137e9740eacd53367d07651fda2c

v160 实机已完成八核启动：SMP45 complete all=1 secondary_running=7 expected=7，CPU1..7 的 timer/IPI 都有记录。此前缩放缓存刷新已成功 rename=0。最近三个稳定提交到显示拷贝样本均值为 20.811/20.647/20.778ms，单次提交约 13.4ms；这不是直接测得的屏幕帧率。用户仍报告帧数低和红蓝反转。

颜色：采用官方 AdrenoMetal f72c5d6729 的 BGRA 兼容路径，设备创建前设置 TU_DEBUG=sysmem,nocb。官方记录 BGRA 经 GMEM 装载/存回可能重复交换红蓝；sysmem 绕开这些传输。上游后来还有真正修改 Mesa GMEM 内存侧 swap 的补丁，见 references/UniXNU-turnip-gmem-memory-side-swap.patch。本版未更新 resident Turnip，不宣称已移植该 Mesa 补丁；采用上游已有兼容方案，需要实机确认本机颜色。
来源 https://github.com/UniXNU/AdrenoMetal/commit/f72c5d6729

性能：v160 日志中的系统 BO 已 WC=1 uncached=1，旧板级 v131 覆盖仍强制逐次整块刷缓存。本版保留 DRAM/跨度验证，每次提交重新逐页核对不可缓存属性；仅系统 WC BO 且全部页面仍不可缓存时跳过重复维护。任何页面属性变化、非 WC 或失信路径都继续维护；已有提交 DSB 和 GPU fence 语义保持。没有开启未经本机证明的全局 I/O coherent 标志。另按上游 db7751c3c3 方向，把每次提交的 28 字 IB 诊断读取改成 gpu-audit=1 才启用。
来源 https://github.com/UniXNU/Adreno740/commit/db7751c3c3

验证：实际最终包 ARM64 缓存决策及页面遍历通过散页、逐页变回缓存、恢复 NC、失信、非 WC、空输入控制；八核调度、A7xx GPU 封包、截图回调、增量安装（2 changed/10 same）、五模块信任缓存加载回归通过。插件所有代码页及依赖验签通过，bridge/Turnip 没变。硬件颜色、帧率改善和稳定性尚待刷机。

相对 v160 只改变 kernel.macho、gpuaddon 和 trustcache；八核启动参数、ADT、UEFI、原系统驱动、Data seed 及固定 84MiB FAT/96MiB boot/24MiB pad 布局保持一致。刷后应见 Plugin161、GTSCOLOUR161 TU_DEBUG=sysmem,nocb、GTSCOHER161 的维护字节减少及 GTSDESKTOP161 的提交耗时。若颜色仍不对，应继续区分全屏 scanout 像素格式和 GMEM 目标纹理，不能仅凭源码验证宣布解决。
