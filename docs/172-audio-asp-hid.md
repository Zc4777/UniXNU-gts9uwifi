v172：音量加键 HID 修正 + CS35L45 ASP 端口使能

Odin AP：F:\Tab S9 Ultra WIFI\out\boot-audio-asp-v172.tar
只含 boot.img，保留 userdata、应用和设置。

v171 现场日志确认：ADSP/PAS/GLINK 已启动，音频服务被打开并收到播放请求；音量加键物理信号已读到，但在最终 HID 报告出口被旧掩码0xa过滤。v172把有效位改为0xe，让 Consumer E9 加键与原有电源/减键一起上报。新增测试覆盖实际生产报告函数，不只测试前面的采样逻辑。
喇叭端对照 CS35L45 上游发现：旧版只开了 ASP RX 声道，遗漏 BLOCK_ENABLES2 bit27（ASP_EN）端口总使能。现按上游打开端口，并在关闭播放路径时关闭，保留其他寄存器位。模拟/数字增益保持10dBV/-12dB，不提高音量来掩盖无声问题。
旧errors掩码含有正常的GLOBAL_EN_ASSERT，所以errors=f不能证明四颗功放都有硬件故障。本版改为L45的EINT1/3/18位定义，记录原始状态，不清除或屏蔽保护故障。
ADSP stage13只在阶段改变时打印，去掉每次GLINK轮询重复输出的日志风暴。此前shared_region附近的启动停顿尚未做精确耗时归因，不能宣称全部解决。
前两次播放会回读功放端口/声道/格式/路由/音量寄存器，另以5秒间隔记录HAL混音、PCM幅度、DSP送出/完成计数和时间基准，便于确认剩余无声位置。

检查通过：最终包ARM64功放程序/ASP使能及关闭位保留、固件完整读取、显示/GPU/电池/缓存/信任/安装兼容；实际HID报告出口8组合键及释放；功放16项控制/PLL失败回退和故障分类；GLINK一万次轮询只打印两次阶段变化。启动FAT84MiB/占位24MiB/boot96MiB、设备树、HAL、TC和GPU资源均保持v171布局与内容，只有内核更新。
实际声音和加键效果仍需刷后确认。

刷好后分别按音量加减、把系统音量调到中间，再播放铃声或音乐；我继续看 GTSAMP172、GTSPCM172 与 GTSKEY64 日志。
AP SHA-256：db6e61c86ae9b057f45d1e1d183b83da22c49221a226fe6b5aa752fca14a4ba7
AP大小：100669440字节
参考：
https://github.com/torvalds/linux/blob/master/sound/soc/codecs/cs35l45.h
https://github.com/torvalds/linux/blob/master/sound/soc/codecs/cs35l45.c
