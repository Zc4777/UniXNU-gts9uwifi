v171：修正 ADSP 固件读取，接入音量加键

Odin AP：F:\Tab S9 Ultra WIFI\out\boot-audio-firmware-v171.tar
只含 boot.img，保留现有 userdata、应用和设置，不需要重新刷 userdata。

v170 实机结果：亮度请求/读回一致且无错误，用户确认可调；四颗 CS35L45（实际 ID35a460）均通过识别/OTP检查。但 ADSP 在读取固件阶段失败，音频服务未启动，因此没有铃声，不代表喇叭已经出声。
根因：原厂 PIT 中 APNHLOS 是150 MiB（38400个4KiB块），原厂 NON-HLOS 的 FAT BPB 声明320 MiB。旧挂载器拒绝超出分区的模板容量，后续备用分区查找又覆盖了真实错误。
本版只在固件专用挂载入口允许缺少未分配的尾部，按实际物理容量限制簇和所有读取，分配表/根目录元数据必须完整；普通 FAT 挂载的严格检查保留。增加 GTSFW171 分区、几何和文件打开日志，并保留首次错误。
音量加键来自 PM8550 GPIO6，按上游定义独立读取，接入 Consumer E9 和原有消抖。只读已经配置好的数字输入，不改 PMIC 复位/电源/引脚配置。若硬件初始配置不匹配，日志会标为未就绪并保留电源/音量减键工作。

验证通过：最终包真实 ARM64 固件 open/read/close、FAT和分段重组路径，在准确150 MiB UFS测试接口下读取两份完整固件并匹配原厂哈希；EOF与越界拒绝；8种组合键/消抖/释放；现有电池/显示/GPU/缓存/信任/安装兼容回归。启动布局、设备树、HAL、trustcache、GPU资源均与v170保持一致，只更新内核。
实际 DSP/PAS/GLINK 能否继续启动及声音输出仍待刷后检查；音量加键也待实机确认。未调整充电与音量增益。

刷好后按一次音量加、减，再点击铃声预览或播放音乐，然后我再抓日志。
AP SHA-256：a1a21ae2c74bf0c30de5b28879f07d252aa48006e8a543e169c9543c728b0b2b
AP大小：100669440字节
参考：
https://github.com/agcarbajo/ubuntu-galaxy-tab-s9-ultra/blob/main/kernel/dts/sm8550-samsung-gts9uwifi.dts
https://github.com/torvalds/linux/blob/master/drivers/pinctrl/qcom/pinctrl-spmi-gpio.c
