# v54 Goodix 实际输入通路（待实机验证）

v53 串口已证实：三笔真实 BGRA 帧完整经过 map/flush/scan/copy，返回 status0、每笔21880320字节，完成 generation1..3。随后两笔 accepted1/reason5 是全层禁用的真实黑帧，完成4/5，显示 powerstate0。没有帧完成伪造。故目前黑屏证据是系统要求 blank/关显示，可能与缺乏输入后空闲有关，未证明 GPU 失效。用户照片是“Swipe up to upgrade”，尚未进入桌面。liveactivitiesd 独立 BRK 循环仍在，本版未声称修复它。

## 真实输入实现

原 Novatek SPI 不是本机硬件。本机原始 DT / SM8550 主线 DT / 同型号 Ubuntu DTS 确认 Goodix GT9916，I2C4/0x5d，SDA44/SCL45，IRQ25低有效，reset24低有效，L14B3.2V及L12B1.8V；原始轴1848x2960，先反转X后交换XY。GENI SE4 的 GPI DMA 后端尚未接入，本版先用同一对引脚的软件 I2C，约5us半周期、GPIO低有效IRQ轮询10ms，GPIO反复读回与线程调度会降低实际速率；不冒称400kHz硬件DMA性能。

GtsGoodixHid.cpp 只切换已确认GPIO/QUP1_SE4复用的44/45，先释放输出再将输出锁存清零，只驱动低电平，高电平由释放引脚获得；拒绝其他复用或初始低电平总线。未读取未开时钟的GENI寄存器，未更改时钟/GPI/SMMU/DMA路由；不重置芯片、不写供电和下载固件。依赖启动固件保留的实际供电和扫描状态；若 rails 关闭/reset 被保持，可能无应答，不能声称本版必定触摸可用。失败恢复44/45原复用、输出锁存和方向，IRQ25只读。可用 gts-goodix=0 明确关闭该通路。无总线恢复脉冲、无强驱动高电平。

先以32位大端寄存器地址读0x10014的28字节版本并校验，PID仅6936/9916允许继续。读取0x10070的长度、分段128字节IC_INFO，各寄存器事务最多256字节；全部checksum、变长结构边界和事件地址/头长/点长核验。仅三星PID6936且报告点长8时覆盖16，其他正确8/16布局保留。一次预读1联系人+头+checksum，16字节布局为26字节，更多联系人从剩余偏移续读；参考原始三星16字节坐标/ID/action/释放规则与8字节Berlin格式，未知事件不制造触摸。校验通过的真实触摸快照才提交，处理抬起与标识符，坐标转换到2960x1848，再归一化HID范围。

真实IOHIDFamily/IOHIDEventDriver保持原始代码，加载并核对原始IOHIDDevice实例208字节后才注册自有NativeHidInput。使用原生十指Touch Screen报告，经其工作队列同步提交；Builtin/DisplayIntegrated及集合报告属性从官方已审阅HID实现参考，针对实际附着的IOHIDEventDriver进行服务分类。没有虚函数表拦截、边缘事件补丁、虚拟Home/自动上滑/认证策略修改。没有承诺系统边缘手势已可用。

## 诊断

GTSTOUCH54 thread：真实线程创建结果；pins：修改前44/45/25配置与电平；firmware pid/checksum：真实芯片读取；layout：真实IC_INFO事件地址/点长；family/matching/base-size：输入族真实加载；running：传输/解析/HID设备启动后到达；event-driver：真正的事件驱动已附着；hid：原始handleReport返回值与真实记录数；sample：总线读取/事件/坏帧/IRQ计数。running不等于触摸被SpringBoard消费，hid成功不等于进入桌面。

stopped stage/error：stage1映射(-10)，stage2复用(-11)/总线低(-12)，stage3读取无应答(-4)/时钟超时(-2)/版本校验(-13)/未知PID(-14)，stage4 IC_INFO长度(-15)/布局(-16)，stage5族加载/ABI(-17)/元类(-18,-19)/启动(-20)。不在失败后继续反复硬件写入。若总线不应答，应继续核对本机L12B/L14B和reset状态；当前包没有盲目复用其他设备电源序列。

## 验证及限制

协议生产头的ASan/UBSan：8/16字节格式、6936覆盖、边界、校验、截断、无效坐标/ID、20000随机坏帧、I2C真实地址线上顺序、读写、NACK、SDA低、SCL超时、超长请求不触碰引脚均通过。生产Pin54类提取测试32种复用/原锁存组合，确认GPIO开漏、不主动驱动高电平及准确恢复；仅将ARM屏障替换为host屏障，正式类源码哈希记录并对比。原始Apple IOHID族完整指令哈希7e4c5104814f2e773d5be13d092dec53ee44ba5a61a81264b229780406e86b72不变，原始207槽位/构造器/报告调用边界逐项审核，自有10个覆盖槽位与官方iOS17桥相同；不是用新版头猜ABI。

完整canonical build/prelink和boot/tar验证通过后才发布。仅boot，保留userdata、原始系统/信任文件、3E、实际9GiB-2MiB、128KiB bootstrap、已工作的v53显示路径和已授权SystemOS/根卷认证。触摸和进入桌面的实机结果仍待刷机日志验证。GPIO通路是bring-up实现，性能/电源管理/重置恢复/GPI DMA/系统边缘手势仍待后续工作。

## 参考

- https://unixnu.com/porting/input
- https://unixnu.com/drivers/sheng-hid-input
- https://github.com/UniXNU/ShengHidInput/tree/71a40e76daeae1bb4127546f96ffa7339c7a06ff
- https://github.com/torvalds/linux/blob/v6.12/drivers/input/touchscreen/goodix_berlin_core.c
- https://github.com/torvalds/linux/blob/v6.12/drivers/input/touchscreen/goodix_berlin_i2c.c
- https://github.com/torvalds/linux/blob/v6.12/arch/arm64/boot/dts/qcom/sm8550.dtsi
- https://github.com/agcarbajo/ubuntu-galaxy-tab-s9-ultra/blob/main/kernel/dts/sm8550-samsung-gts9uwifi.dts
- 同型号固定tree revision的support-samsung-goodix-16-byte-events.patch及upgrade-partial-goodix-samsung-events.patch，见reference-primary/reference-ubuntu与source-sha256.json。


已发布：out/boot-goodix-input-v54-3E.tar
SHA256 c92a3e1fa8318f7baa24b031f16415d3b49a4727695b5760af5040d8cc22f110
只刷Odin AP，保留userdata，刷后实机触摸待验证。
