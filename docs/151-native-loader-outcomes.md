

本地gts9uwifi v151移除iOS17不支持的OSLogStore scope0调用及无用logging权限；原始ARM64四路径已证明scope0返回nil且不写错误。新增有界内核记录：backboardd/monitor的GPU匹配、Metal属性读取、插件和运行库open/mmap/库验证的原始结果。剥离观察语句后原MAC检查、返回值与保护参数保持。生产helper53例ASan/UBSan、原始scope四例、原生启动6路径、执行MAC9路径、信任加载及打包通过。内核与记录器变化，GPU用户态和84MiB启动布局保持。实际backboardd阻断点与GPU界面仍未解决。

v151：修复无效日志接口，直接记录实际装载检查结果
包：boot-gpu-loader-trace-v151-3E.tar，100669440字节，仅boot.img。
SHA256：ac2179655b259667ecd365147015cca3eb7230491fcca8e5ef2b2ae33a6775a3
Odin选AP，保留Data，不双清，无需PREPARE；不自动刷机/重启/抹Data。回退v150或v149。
v150实机：serial-gpu-live150连接2，从159924字节；原生Metal发现成功读取1个本机设备，正确名称/类，monitor确实进入Plugin149 init后按进程策略退出。手动NSBundle也成功。3次OSLogStore均nil且无错误；仍无backboardd插件入口，GPU界面未接入。
已定位并修正一个真实缺陷：当前OSLog原始UUID48c040357dd7301a92f758dfc226cfde，+[OSLogStore storeWithScope:error:]只接受1；scope0直接返回nil不填NSError。已执行原始60字节ARM64的4条scope路径验证。原官方参考的scope0接口在此OS不可用，现移除调用与3项无用logging权限，不再把它误判为权限失败或“没有日志”。
新内核GTSIO151记录本机GPU匹配与MetalPluginName/ClassName属性原始MAC返回值和对象是否存在。GTSLOAD151记录backboardd/monitor打开本机插件、Info.plist、bridge与Turnip时原始open/mmap/library-validation结果。只观察，不改变原MAC检查、返回值、保护参数或设备列表。各进程文件允许日志最多64、拒绝日志32，IO日志64。matching-services present=1仅表示有iterator，不等同于找到GPU。
GPU插件/Turnip/运行库与150完全相同；内核增加有限跟踪，monitor删除无效系统日志调用。84MiB FAT、96MiB boot、24MiB填充、kernel起始簇/偏移、UEFI/DTB/配置/ADT/scratch保持。原Apple可执行来源哈希30项、原信任模块0/2/3/4保持；owner仅更换monitor一项。
验证：实际内核/monitor构建；生产范围/限额helper53例ASan/UBSan；原始scope ARM64四例；剥离观察语句后3份安全/IO源码与原版逐字节一致；最终AP原生启动gate6路径、原执行MAC诊断9路径、五模块ARM64信任加载、签名和FAT/boot/tar往返均通过。hardware_tested=false。
下一轮看GTSIO151/backboardd是否匹配/属性拒绝，以及GTSLOAD151的具体文件与状态，再据实修GPU加载。不能声称已解决尚未确认的设备加载根因。没有新增绘图自测，也没有开放全部进程。
采集PID62288继续只读COM4，work/serial-gpu-live150，下一连接预计3；Plugin149标签仍属未更改的插件，Loader151与GTSIO151/GTSLOAD151识别新版本。
工作目录/mnt/c/Users/Zc4777/Documents/Codex/2026-11-11/f-tab-s9-ultra-wifi/work/gpu-loader-trace-v151。
