v170：喇叭与亮度控制（保留现有 Data）

Odin 的 AP 选择：F:\Tab S9 Ultra WIFI\out\boot-audio-brightness-v170.tar
这个 AP 仅含 boot.img，不包含 userdata。正常升级即可，不需要重新刷 userdata 或清空 Data。

本版接入 SM8550 ADSP/PAS、GLINK/GPR/AudioReach、输出 HAL 和四个 CS35L45 喇叭，按本机的 PRIMARY_MI2S 与左右声道路由适配。采用保守的初始增益，未接麦克风。固件只读设备现有 apnhlos 分区并经 PAS 验证，没有改写该分区。
亮度按 Samsung ANA38407 的 DCS 0x51（0–2047）写入并通过 0x52 读取确认；系统亮度请求异步处理，保留渐变。音频工作线程在 GPU 初始化后启动。
保留 v169 已在重启后日志确认的约 120 Hz DPU 刷新配置。面板刷新率不等于应用渲染帧率。

已通过最终包 ARM64 电池、刷新率、GPU 调频、fence、缓存、信任、安装兼容和功放程序回归，以及音频核心与亮度包/MMIO 的主机检查。原系统可执行代码哈希、启动 FAT/24 MiB 占位布局和非目标资源均已核对。ADSP 与音频 DMA 的内存保留已写入实际打包设备树。
实际声音、DSP/PCM 运行和亮度滑块效果仍需刷入后确认，不等于已通过实机测试。首次全新 Data 的 verify_swap 报错未宣称修复；补充了有限诊断。充电问题按要求留待后续，本版未调整充电电流。

刷好进入系统后，拖动几次亮度滑块，再播放音乐或视频。我再根据 GTSBL170、GTSADSP170、GTSAUDIO170 日志检查实际进展。

AP SHA-256：8db197a655e2346f5723f5f58328c899af36cba765fd55bce00c54f9edbe0f2d
AP 大小：100669440 字节

参考：
https://unixnu.com/porting/display
https://unixnu.com/porting/power
https://github.com/agcarbajo/ubuntu-galaxy-tab-s9-ultra
ShengUfs 音频基线：c2d8230fbdef56780250c58a802ceb312108c4ae
源码、测试和参考文件哈希保存在同目录的 audio-brightness-v170-20261113。
