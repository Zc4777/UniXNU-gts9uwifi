# GopFramebuffer

先按[适配流程](/zh/porting/display)准备板级输入、修改源码、接入构建并逐步验证。

使用固件 GOP 交接的 framebuffer 呈现。

[源码仓库](https://github.com/UniXNU/GopFramebuffer).

实现通过 PE_current_console 读取固件 framebuffer，并集成所选 MobileFramebuffer ABI。板级接口提供显示策略和 GPU scanout 集成。

## 集成

组件目录记录实现范围、硬件与 OS 要求、板级依赖、源码版本、构建阶段、输出和运行时标识符。所选配置按依赖顺序运行构建命令。

```sh
./unixnu build kernel -D ../UniXNU-sheng
```

[组件目录](/zh/reference/components)


## 本地 gts9uwifi v48 显示实验

SM-X910的21H461测试包接入原始Legacy显示族与真实PE framebuffer资源，核对原始可执行哈希及358槽ABI后构建CPU呈现后端；未接入GPU，未启用其他设备电源/触摸探测，不改客户端虚表。BootProgress必须保持关闭。现有请求边界测试、对象/接口检查及完整内核/预链接通过；实际显示注册、画面与桌面仍待实机验证。


本地gts9uwifi v50：实机寄存器及原始mode对象均证明preferredScale为0，虽然晚期unit-scale设为1。将1:1逻辑缩放与旋转0提前写入启动chosen ADT，仅变更这两项元数据，内核沿用v49。模式及桌面效果待实机核验。


本地v51：v50仍收到scale0；原始MG读取chosen的4字节整数格式正确。新增真实属性检查，并在已核验可写Data上对两个固定MG缓存做NOFOLLOW/正规文件/同mount检查后RENAME_EXCL保留备份。用户偏好、keybag、原始回答及验证不改。保护测试和内核/固件检查通过，缓存实际存在与桌面效果待实机。


本地v52：仅在真实映射已核验、即将实际复制帧时释放早期文字控制台，USB日志保留。新增有界client/验证/拷贝/完成事件和4次workloop计数，不把注册当作呈现或桌面。保护测试和内核/固件检查通过，实机效果待核验。


本地v53：用户照片已显示升级引导，随后刷黑；v52首笔swap接受后没有完成标记。默认不显式release文字屏幕，增加自有帧路径prepare/map/flush/scan/copy有界阶段日志。保护测试及完整构建通过，黑屏实际效果待核验。Goodix触摸和GPU未接入，不伪造能力。


本地v56：v55已读真实6936并成功提交数百次HID；用户仍见黑屏/日志。呈现前使用kPEDisableScreen暂停视频日志，不走release/进度初始化；自有关键诊断用kprintf。补齐自有HID接口/事件服务分类，输出原有前8帧非黑像素/颜色统计、有限registry/坐标与坏帧分类。保护测试及正式ABI/构建通过，屏幕/实际UIKit输入仍待刷机验证，GPU未接入。


本地gts9uwifi v142：v141实机已通过系统Metal私有绘图、IOSurface直接绘图及双IOSurface采样合成，目标4096像素、8192字节填充和源分配区完整性正确；最终123/123，关闭后BO和子VM均为0。注册表确认无NativeGOPPresenter服务、无MetalPluginName。本板构建现编译并延迟初始化官方呈现服务，将其放在现有显示节点旁，使用真实GOP资源及相同板级缓存映射策略。本阶段仅通过完成96任务的现有owner AGX连接读取40字节模式，不开放新呈现客户端、用户扫描缓冲映射或等待/完成接口，GPU预算及权限不变，原CPU显示复制继续工作。v142的服务注册和模式仍待实机验证，尚未启用桌面Metal。


本地gts9uwifi v143：v142实机呈现服务注册成功，模式2960×1848、行距11840、缓冲21880320字节，原GPU三段及123/123清理均通过。v143在完成fence123后增加一次准确owner的映射专用AGX连接，不创建GPU VM，仅允许模式RPC及缓存的前1MiB扫描缓冲子描述符，缓存属性沿用真实GOP映射。原3次GPU打开和8次运行时提交预算保持；原任务页面导入上限从64KiB增至1MiB。探针让GPU清绿私有BGRA纹理、复制64行到真实扫描缓冲、检查像素和其余保护区，保持750毫秒，再由GPU复制回保存的原始画面并校验。超时保留映射、端口和GPU对象。本地验证不代表实机屏幕传输通过；桌面插件和backboardd仍未启用，正常显示复制并发可能造成校验不一致。


Local gts9uwifi v144 directly integrates backboardd Metal discovery through the actual audited IOAcceleratorES subclass and owner-signed plugin. Normal display swaps use the official GPU scanout client/presenter;no startup colour/drawing probes. Backboardd has a separate512MiB VA/64MiB BO policy and scoped continuous submission;other desktop processes remain unadmitted. Plugin load,frame counts and failures are serial logged. Original executable/trust modules and native security paths remain. Local build/policy/signature/final-image checks passed;desktop discovery,QuartzCore compatibility and sustained rendering are hardware-pending.


Local gts9uwifi v145 fixes a concrete startup dependency: GPU initialization no longer waits for a desktop frame or sleeps15s. A bounded60s readiness/worker-failure gate runs after Data/addon preparation and before launchd;only actual qualified GPU plus registered accelerator count as ready. Original plugin/monitor/addon/trust and client scope are byte-identical to144. Local deadline and actual final ARM64 gate checks passed;early hardware initialization/discovery remain pending. Backboardd-only integration is not full-system multi-process GPU qualification.

gts9uwifi v157 启用 2× 逻辑显示缩放，Preferences 和 iconservicesagent 各自创建 Metal 客户端，扫描输出仍由 backboardd 管理。打包验证通过，应用内容和逻辑缩放待实机确认。
