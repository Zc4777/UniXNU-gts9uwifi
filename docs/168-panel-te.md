v168 面板 TE 和 DPU 时序采样

Odin AP 选择 boot-panel-te-v168.tar，保留 Data，跳过 PREPARE 和双清。从 v167 升级，可刷回 v167。
SHA-256 320a9025b5e9ac7d4312ce294777a7eed36afb18af521a5a29873c261986bf2c

启动后并有系统帧提交时，GTSTE168 输出三星面板 TE 引脚的边沿采样和 DPU 的 tear-check 配置。这个版本只读取寄存器，面板模式尚未切换。v167 实机 DPU 测到约 60 Hz，电池已返回硬件读数。三星 ADSP 输入已从原厂固件提取并校对，未装入此包。
