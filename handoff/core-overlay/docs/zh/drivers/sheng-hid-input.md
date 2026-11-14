# ShengHidInput

先按[适配流程](/zh/porting/input)准备板级输入、修改源码、接入构建并逐步验证。

sheng 触控、按键与 IOHIDFamily 的集成。

[源码仓库](https://github.com/UniXNU/ShengHidInput).

实现使用 sheng 触控状态和 IOHIDFamily 2031.120.4 ABI。archive 构建器读取已确认的预链接 candidate 和 ABI 记录，需要板级触控策略与所选 OS ABI。

## 集成

组件目录记录实现范围、硬件与 OS 要求、板级依赖、源码版本、构建阶段、输出和运行时标识符。所选配置按依赖顺序运行构建命令。

```sh
./unixnu build kernel -D ../UniXNU-sheng
```

[组件目录](/zh/reference/components)

iPadOS 26 的源码构建方法及当前链接、运行时限制见[公开源码驱动构建](/zh/porting/migration#source-drivers)。历史 iOS 17 真机结果不代表该路径已通过验证。


本地gts9uwifi v54：接入本机Goodix GPIO-I2C、真实版本/布局核验、6936 16字节事件及原始IOHIDDevice十指报告；失败恢复引脚。不下载固件、不写电源/reset、不模拟上滑、不拦截虚函数表。协议与引脚ASan/UBSan、原始207槽HID ABI审计及正式构建通过，实机触摸与桌面仍待验证。


本地v55：v54实机stage2/-12显示总线保留了下拉。改为本机I2C强上拉并跨开漏操作保持，IRQ输入弱上拉；真实显示后使用本机已验证RPMh路径请求DT的L12B1.8V/L14B3.2V并执行reset24低高时序。共享供电不关闭、超时停止并保留命令。正式代码ASan/UBSan和ABI/构建通过，触摸实机效果待验证。


本地v56：v55已读真实6936并成功提交数百次HID；用户仍见黑屏/日志。呈现前使用kPEDisableScreen暂停视频日志，不走release/进度初始化；自有关键诊断用kprintf。补齐自有HID接口/事件服务分类，输出原有前8帧非黑像素/颜色统计、有限registry/坐标与坏帧分类。保护测试及正式ABI/构建通过，屏幕/实际UIKit输入仍待刷机验证，GPU未接入。


本地v57：v56真实白色帧/CPU呈现成功，但用户仍反馈触摸无效，298/782触摸读取校验失败。缩短I2C等待、最多3次checksum及前后头一致快照；外层只ACK一次，不放宽验证。仅重发自有已分类HID事件服务的属性通知/异步注册，记录真实open状态；不冒称UIKit已消费。保护/协议/生产快照测试及ABI构建通过，硬件结果待刷机。


本地v58：v57实机447事件/bad0，但本体/接口open0，只有DriverKit事件服务open1。新增精确限定自有Product/I2C/触摸usage的原始内核IOHIDEventDriver匹配，要求真实解析器及设备打开后才上报；不改Apple指令、全局DriverKit或客户端权限。构建/ABI/包验证通过，实际交互待刷机。


本地v59：v58底层接口与原始解析器均open1且用户反馈不再黑屏，上滑仍无响应。正常继承原始事件驱动，仅为真实边缘起点接触保留边缘标记，原事件/options转发一次；不写原始vtable、不生成手势。完整220槽/264字节及事件API审计、生产策略/派发ASan/UBSan与正式构建通过，实际边缘事件及界面效果待刷机。
