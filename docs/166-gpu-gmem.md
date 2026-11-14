v166 上游 GMEM 和显示计数

Odin AP 选择 boot-gpu-gmem-v166.tar，保留 Data，跳过 PREPARE 和双清。从已能显示桌面的 v165 升级。可刷回 v165，其插件继续加载原版 Turnip。
SHA-256 465978e43cd0510052eeefa7260b107b79b2e516b79ff97605d874ed0f5dd691

v165 发布 120 Hz 合成属性，三个 30 秒采样的 DPU 接口帧计数各增加 1800。当前 DPU 约 60 Hz，三星面板 120 Hz 硬件模式尚未切换。v166 修正命令模式计数判定，日志 GTSTIMING166 报告接口频率。

v166 安装采用上游 GMEM 内存侧颜色交换补丁的 iPadOS 17 Turnip。Metal 插件自动选择 GMEM 或系统内存渲染，原版 Turnip 作为备用。增量包复用 Data 已有的 Metal 桥接库。签名、依赖、最终包 ARM64 安装器及 GPU 回归检查通过。实机观察 GTSGMEM166、GTSTIMING166、GTSCADENCE165，验证渲染、颜色及滑动帧率。
