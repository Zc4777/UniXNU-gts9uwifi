v169：120 Hz 分频修复 + 全新 userdata

本次重新刷 Data：Odin AP 选择 F:\Tab S9 Ultra WIFI\out\AP-v169-clean-userdata.tar。
文件同时包含 boot.img 和 userdata.img.lz4，不需要再选择单独的 userdata 文件。
会清空 iPadOS Data 的应用和设置，首次开机按全新 Data 初始化。后续开机正常保留数据。本操作不等于物理安全擦除。
上次日志电量只有 2%，接着外部电源仍净放电约 935 mA，最后进入 PagingOff。请先关机充足电再刷。

v168 实机面板 TE 为 120.012 Hz，但 DPU 自动刷新是每两个 TE 一次。v169 在寄存器配置匹配时改为每一个 TE 一次，延时复测 DPU 帧计数；未达到 110–130 Hz 会回退。刷入后以 GTSPANEL169 active=1 的实机日志确认。面板刷新率不等于桌面渲染帧率。
电池判断已修正：外部电源连接但持续明显放电时，显示为未充电。没有更改电池的低电量保护。
全新 Data 会补齐旧版依赖的 Metal bridge 和原版 Turnip，同时安装当前 v166 GMEM、插件及桌面资源。安装前校验内核固定的资源 SHA-256，启动信任缓存包含四份 GPU 可执行文件签名。
喇叭 ADSP 尚未接入，此包不含喇叭修复。

验证通过：最终包 ARM64 显示分频门禁与回退判断、电池、GPU 调频、fence、缓存和信任加载；全新 Data 14 文件安装、旧 userdata 升级，以及损坏和 I/O 错误拒绝；生产 UFS 清单解析与 Data 空位图恢复；LZ4 完整解压和稀疏块位置；原有签名系统四个窗口哈希保持一致。实际刷机、120 Hz 和长时间帧率仍待实机确认。

清空 Data 的完整 AP SHA-256：a50c3512de311f815e2a78d11552b5d08d59f632f5a85cdcd01ca66d5ffbdf21
只升级 boot 的 AP（保留原 Data）：boot-panel120-v169.tar
boot AP SHA-256：8fb219a2e6961b41087fd3bc7b0fb524997b377d05d26c279f60139a85a26fca

源码参考：
https://github.com/torvalds/linux/blob/master/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_intf.c
https://android.googlesource.com/platform/system/core/+/android-8.1.0_r1/libsparse/sparse_format.h
