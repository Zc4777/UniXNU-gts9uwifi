

本地gts9uwifi v150仅更换owner记录器；v149已经采集到实机成功启动。记录器先走原生Metal发现再做NSBundle装载，在创建GPU设备前仍被插件拒绝；按官方OSLogStore接口与精确logging权限读取有界的插件/Metal加载错误。内核、插件、Turnip及实机可启动84MiB布局保持。加载根因和界面GPU仍未解决。主机串口采集已修复状态替换/临时文件冲突导致退出的问题，PID62288记录到serial-gpu-live150。

v150：补齐系统Metal发现与实际加载错误记录（不是GPU已修好）
包：boot-gpu-system-discovery-v150-3E.tar，100669440字节，仅boot.img。
SHA256：a50c51581f00aa9d8223d1c1028827bb28ab5d873fa26f4b8e2ef19e3b61e15d
Odin选AP，保留Data，不双清，无需PREPARE。回退v149（已采集实机成功启动）。不自动刷机、重启或抹Data。
v149实机：新serial-gpu-live150 connection1，从0字节，Loader149证明版本；完整启动并运行backboardd。76次swap接受/完成，68次CPU复制；没有backboardd插件入口，系统GPU未接入。
修复主机采集：旧进程338328因状态文件替换/遗留temporary冲突退出；现PID62288，只读COM4，目录/mnt/c/Users/Zc4777/Documents/Codex/2026-11-12/f-tab-s9-ultra-wifi/work/serial-gpu-live150。已实际持有状态文件2秒模拟Windows拒绝替换，采集继续运行。无serial写命令，仅沿用SETDTR。
修复观察缺口：旧monitor仅NSBundle手动装载，跳过Metal系统发现。新monitor先读IOAcceleratorES的实际MetalPluginName/ClassName，仅恰好一个本机服务时调用原始MTLCreateSystemDefaultDevice；本机插件仍在创建native设备前拒绝monitor，不做GPU提交/绘图。然后单独报告NSBundle结果。
沿用官方NativeOsLogExport的OSLogStore系统读取方式与logging.admin/diagnostic/stream三项权限，3次读取，筛选backboardd/amfid/kernel里的插件路径与Metal加载错误，最多42条新日志、每轮5万条扫描；utility优先级，无额外文件日志或无关进程消息导出。异常、缺类、无store/枚举失败明确记录，不冒充“无错误”。
仅替换monitor和对应一项owner签名，addon仍7文件。内核、插件149、Turnip、UEFI/DTB、84MiB FAT/96MiB boot/24MiB填充和kernel位置与实机可启动v149保持。逐页签名、精确依赖/权限、实际最终ARM64信任装载和打包往返通过，hardware_tested=false。
看Loader150 matching-status/service/original-default-device和System150错误；Plugin149 process=gtsgpuprobe113是monitor预期拒绝；只有process=backboardd及Desktop144 device/presenter/frames才是系统GPU证据。原GPU问题根因仍未确认，此版不称GPU修复成功。
其他移植的多进程GPU、对象容量、背压修复未整套合入；当前系统GPU范围仍backboardd。参考Turnip布局保留，static桥接已在149撤回。
下一连接预计serial-gpu-live150 connection2。工作目录/mnt/c/Users/Zc4777/Documents/Codex/2026-11-11/f-tab-s9-ultra-wifi/work/gpu-system-discovery-v150。
