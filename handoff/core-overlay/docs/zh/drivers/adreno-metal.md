# AdrenoMetal

先按[适配流程](/zh/porting/gpu)准备板级输入、修改源码、接入构建并逐步验证。

AdrenoMetal 通过 metal2vulkan 和 Turnip 提供 Metal 前端。它通过 `MTLAddDevice`
发布设备，翻译 AIR，并向内核 GPU 接口提交任务。

| 字段 | 值 |
| --- | --- |
| 仓库 | [UniXNU/AdrenoMetal](https://github.com/UniXNU/AdrenoMetal) |
| 实现 | A740/SM8550 图形栈和所选 OS ABI |
| 依赖 | Adreno740、Turnip、metal2vulkan、IOGPUFamily 和 IOSurface 接口 |
| 板级输入 | 固件、电源策略、内存布局、显示集成 |
| 已验证设备 | sheng |
| 运行时插件 | `NativeAdrenoMetal` |

sheng 已运行 GPU 合成桌面。导出的 pipeline cache 可在后续启动复用。桌面空闲时，
render server 会预编译系统镜像中的全部 Metal 库：payload 带有库列表
（`NativeAdrenoMetal.primelist`），以及一份 cryptex 中 QuartzCore 库的副本，因为
render server 的沙盒访问不到 cryptex 路径。120 Hz 下空闲桌面每 250 ms 提交约
6 个命令缓冲区，所以只有超过 8 个时预编译才会等待。日志 PR 行显示进度；sheng 上
162 个库已全部预编译。有列表时 render server 不扫描目录，并且只在显示空闲时读取
每个库。
列表、pipeline 包和续编译规则见[预热着色器缓存](/zh/porting/gpu#shader-warmup)。

无法编码的 render pass 仍返回 encoder，并拒绝其命令缓冲区：RenderBox 会缓存
encoder 的方法，不能接受 nil。每个进程的第一个问题由出错
的线程写入驱动的进程文本行。

```sh
python3 scripts/build-turnip-darwin.py --target ios
python3 scripts/build-adreno-metal-plugin.py
```

运行时流程、发布命令和检查见 [Adreno740](/zh/drivers/adreno740)。


Local gts9uwifi v146 corrects the actual145 AMFI refusal: MH_BUNDLE had an empty XML/DER entitlements blob. Remove the old signature and sign with no entitlements input. Strict verification requires slots5/7 absent and validates every code page;old-empty and damaged-page controls fail. File-backed sections are unchanged. Kernel145 and all other userspace are byte-identical;only addon plugin bytes and its owner trust hash change. AMFI remains enabled. Hardware loading/device creation/desktop rendering remain pending.


Local gts9uwifi v147 moves plugin entry logging ahead of super init,process filtering and IOKit export resolution,and adds +load identification and exact early-refusal reasons. Existing owner monitor uses NSBundle preflight/load errors and principal-class reporting without creating a GPU device or drawing. v146 signature refusal disappeared,but no backboardd entry was observed;root cause still unknown. Kernel/rendering/permissions unchanged,bundle remains without XML/DER entitlements. Monitor load success does not establish backboardd authorization. Hardware logs required.


本地gts9uwifi v148按官方iOS17布局静态链接与v122实机相同来源哈希的桥接库，Turnip放入插件包内，去掉动态库的XML/DER空权限块；Turnip可执行代码保持。插件装载依赖仅为系统库，按自身位置寻找Turnip。内部FAT因容量从84增至88MiB，boot总大小96MiB、24MiB填充、内核、UEFI与DTB保持。逐页签名、篡改拒绝、FAT/AP往返及最终ARM64信任加载检查通过。root记录器加载不等于backboardd沙盒成功；实机入口/渲染待验证，系统客户端仍限backboardd，未声称整个系统已加速。


Local gts9uwifi v149 restores the proven v147 84MiB FAT/96MiB boot/24MiB pad and original packaging pipeline after the owner reported v148 UEFI Boot returned Not Found. The bridge uses v147's unchanged dynamic library;only bundle-local Turnip placement and its no-entitlement dylib signature are retained. Kernel,UEFI,DTB,config,ADT,scratch,BPB and kernel FAT offset match v147. Actual firmware PE inspection shows a64MiB addon read limit,excluding an imagined8MiB limit. Exact failed firmware path has not been captured. Host verification is not hardware boot proof;v147 remains recovery. System GPU scope still backboardd only.


本地gts9uwifi v150仅更换owner记录器；v149已经采集到实机成功启动。记录器先走原生Metal发现再做NSBundle装载，在创建GPU设备前仍被插件拒绝；按官方OSLogStore接口与精确logging权限读取有界的插件/Metal加载错误。内核、插件、Turnip及实机可启动84MiB布局保持。加载根因和界面GPU仍未解决。主机串口采集已修复状态替换/临时文件冲突导致退出的问题，PID62288记录到serial-gpu-live150。


本地gts9uwifi v151移除iOS17不支持的OSLogStore scope0调用及无用logging权限；原始ARM64四路径已证明scope0返回nil且不写错误。新增有界内核记录：backboardd/monitor的GPU匹配、Metal属性读取、插件和运行库open/mmap/库验证的原始结果。剥离观察语句后原MAC检查、返回值与保护参数保持。生产helper53例ASan/UBSan、原始scope四例、原生启动6路径、执行MAC9路径、信任加载及打包通过。内核与记录器变化，GPU用户态和84MiB启动布局保持。实际backboardd阻断点与GPU界面仍未解决。


本地gts9uwifi v152修复v151实机捕获的backboardd桥接库映射EPERM路径：原运行时代码与初始化数据保持，改用插件包内@loader_path、正常执行文件模式及无权限块的动态库签名。接入官方普通帧缓冲/IOSurface设置。保留v151 Data中的相同Turnip以维持84MiB布局；实际ARM64安装流程已验证保留未列文件。v151内核保持，backboardd新映射和GPU渲染需实机确认。


gts9uwifi v152 实机确认 backboardd 映射了包内桥接库并进入插件。设备创建返回 nil，串口未见 Turnip 映射。v153 尝试渲染服务和 Darwin 缓存目录，写入失败按缓存未命中处理，并记录初始化错误。ARM64 打包、安装器和信任缓存检查通过。设备创建和 GPU 合成仍待实机验证。

gts9uwifi v157 启用 2× 逻辑显示缩放，Preferences 和 iconservicesagent 各自创建 Metal 客户端，扫描输出仍由 backboardd 管理。打包验证通过，应用内容和逻辑缩放待实机确认。


gts9uwifi v161 采用上游 AdrenoMetal f72c5d6729 的 sysmem,nocb BGRA 兼容策略，未更新 resident Mesa。对系统 WC BO，每次提交逐页核对不可缓存属性后才跳过重复整块维护；任一页变回缓存或失信仍维护。IB 头诊断改为 gpu-audit=1 开启。最终包 ARM64 策略及回归验证通过。v160 实机确认八核及逐核 timer/IPI，v161 的颜色和延迟改善仍待实机。
