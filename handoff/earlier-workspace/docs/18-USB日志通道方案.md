# 18 · USB 日志通道（QcomXnuUsbDebug）

目标：**不用拍照**就能看到内核日志。结论：UniXNU 里已经有现成方案，但不是"打开一个开关"，
需要把 `QcomXnuUsbDebug` 组件接进来。本文记录查到的事实、已完成的接线、以及剩余工作。

---

## 1. 为什么不是"让固件的 USB 驱动工作"

试过，失败（记录在 `docs/17` §3.2 与本轮照片）：

- `GTS9UWIFI_USB_HW=1` 只放 USB 设备驱动 → 固件停不住/卡住，屏幕报
  `PrePareRfsProtection: Failed to Locate SCM Protocol! Status = Not Found`
  （`ERROR: C9000002:V03000007`），即三星 RFS 保护要安全世界，自编 UEFI 拿不到。

所以 **UEFI 侧的 USB 不可用**。日志必须从 **XNU 内核里** 走。

---

## 2. 上游已有方案：`QcomXnuUsbDebug`

`components.toml`（FFT-infra 的 UniXNU fork）里有：

```toml
[[component]]
id = "QcomXnuUsbDebug"
function = "CDC-ACM debug console over the DWC3 controller"
repository = "https://github.com/FFT-infra/QcomXnuUsbDebug.git"
revision = "18bcc385bc0c97ff38343a83040f19711392867b"
build = ["{component}/scripts/build.py",
  "--compile-record", "{tree}/build/xnu/ios-obj/.../pe_kprintf.o.json",
  "--soc", "soc/Sm8250.h", ...]
```

- 它是**自写的 CDC-ACM 控制台**，直接接管 DWC3；
- 主机侧枚举成 `1209:316D`，名字 `QcomXnuUsbDebug`（Windows 上是 COM 口）；
- `alioth` / `munch` 两个移植在真机上验证过："the kernel log is readable on the host.
  It is the only channel that keeps a record after the panel has moved on."

**关键：仓库里已经有 `soc/Sm8550.h`**（1179 字节），值来自 SM8550 真机 DT：

```
GCC_BASE 0x00100000   USB CDC/Rs 段 0x39000 段（CBCR 0x39018/0x39088/0x3908c/0x39028/0x39024）
DWC3_BASE 0x0a600000  SMMU_BASE 0x15000000  STREAM_ID 0x40
QSCRATCH_HS_PHY_CTRL 0xf8810  VBUS_MASK bit20|bit28   VID/PID 1209:316d
```

---

## 3. 已完成（2026-11-09 08:53）

1. 克隆源码到 `~/unixnu-work/QcomXnuUsbDebug`（pin 到 `18bcc38`）；
2. `components.toml` 追加了 `QcomXnuUsbDebug` 组件条目（`--soc soc/Sm8550.h`）；
3. `board.toml`：
   ```toml
   include = [..., "ShengUfs", "QcomXnuUsbDebug"]
   archives = [..., "component:ShengUfs", "component:QcomXnuUsbDebug"]
   ```
4. `unixnu build kernel` 通过，组件被自动 fetch 进 `tree/drivers/QcomXnuUsbDebug` 并编译出
   `tree/.cache/qcom-usb-debug/libQcomXnuUsbDebug.a`（422,640 字节）。

**但内核里没有符号**（`qcom_usb_debug_init` 计数 0）：归档编好了却没链进去。

---

## 4. 还差三件事（照 alioth 的做法）

### 4.1 打 XNU 补丁（`patches/darwin23/`）

`0001-qcom-usb-debug-console.patch` 改 5 个文件：

| 文件 | 改动 |
| --- | --- |
| `pexpert/arm/pe_kprintf.c` | `PE_init_kprintf()` 里先调 `qcom_usb_debug_init()`，成功则 `PE_kputc = qcom_usb_debug_putc` |
| `osfmk/console/serial_console.c` | `_cnputs()` 里先把原始字节喂给 `qcom_usb_debug_write()` |
| `osfmk/kern/printf.c` | `consdebug_putc` 防重入（和我们修双写是同一个位置） |
| `osfmk/kern/debug.c` | `panic_spin_forever()` 调 `qcom_usb_debug_panic_drain()` |
| `osfmk/console/serial_general.c` | 避免 printbuf 截断 |

`0002-qcom-usb-debug-worker.patch` 是 worker/队列部分。

### 4.2 定义 `XNU_QCOM_USB_DEBUG=1`

补丁全部包在 `#if XNU_QCOM_USB_DEBUG` 里；需要在 XNU 的编译选项里加上
（`build-xnu-4k-baseline.sh` 的 `PERSONALITY_CFLAGS`，和 `XNU_NATIVE_UFS` 同一个位置）。

### 4.3 force-load 归档

内核链接只认 `KERNEL_EXTRA_ARCHIVES` 里的 `-Wl,-force_load`。
`ShengUfs` 是靠 `XNU_NATIVE_UFS=1` 加进去的；`QcomXnuUsbDebug` 需要在
`build-xnu-4k-baseline.sh` 里加一段同样的 `-force_load`（alioth 是通过 os 补丁做的）。

### 4.4 启动参数

`board.toml` 的 `kernel_args` 加：

```
qcom-usb-debug=1 qcom-usb-ctl=1
```

---

## 5. 需要注意的两个风险

1. **SMMU**：组件会"回收"固件留给 USB 的 SMR 条目（stream `0x40`），
   条件是该 context bank **翻译关闭且没有页表**；否则拒绝。SM8550 的 USB stream ID 是 `0x40`
   （`soc/Sm8550.h`），和我们 UFS 用的 `0x60` 不冲突。
2. **PHY/电源**：SM8550 头文件注释写着 "Inherited PHY/power only"——USB3 PHY（QMP）和
   eUSB2 repeater 的上电没有在组件里实现，依赖固件遗留状态。sheng（同为 SM8550）的
   `QcomDwc3` 组件有完整实现，可作为参考。

---

## 6. 下一步（按顺序）

1. 把 `patches/darwin23/0001`、`0002` 加进我们的 XNU 补丁序列（`UniXNU-gts9uwifi/patches/xnu/series`）；
2. `XNU_QCOM_USB_DEBUG=1` + force_load；
3. 加启动参数；
4. 刷机验证：Windows 设备管理器出现 COM 口（VID 1209 PID 316D），用 PuTTY/串口工具读。

如果第 1、2 步做完内核能起来且枚举成功，以后所有调试都不用拍照了。

---

## 7. 首次真机结果（2026-11-09 09:0x，镜像 e5862b30…）

内核侧全部接好了，验证通过：

`
strings kernel.macho | grep qcom_usb_debug
  qcom_usb_debug_init          6
  qcom_usb_debug_putc          2
  qcom_usb_debug_write         4
  qcom_usb_debug_panic_drain   4
`

真机现象：

1. **PC 没有枚举到任何新设备**（设备管理器无变化）；
2. 屏幕上的 panic 又出现**双写**（pplleeaassee）；
3. 内核跑到了 lock_InitializeThread 之后，panic 文本里出现
   @@0xDDOSMetadataClass::... 一类内容。

判断：qcom_usb_debug_init() 把 USB console 挂上了（所以输出通路变了、双写回来了），
但 **DWC3 控制器/USB PHY 没有真正上电**——soc/Sm8550.h 的注释就是答案：
"Inherited PHY/power only"，即该头文件只继承 PHY/电源的**状态**，没有实现上电序列。

### 结论

QcomXnuUsbDebug 能解决"日志从内核出去"的问题，但它的 SM8550 支持只到"寄存器地址正确"这一层，
**USB3 PHY（QMP）+ eUSB2 repeater + VBUS 的上电**没有实现。sheng（同为 SM8550）的
QcomDwc3 组件里有完整实现（QcomEusb2Phy.h / QcomQmpUsb3.h / QcomUcsi.h），
那是补这块的参考来源。

### 双写的原因

USB console 变成 PE_kputc 之后，视频 console 的 cave 仍然在位，
两条路径各写一次；补丁里的 qcom_usb_pe_kputc_reenters_console() 只防了
console_write_unbuffered 那一种，没有覆盖我们自己的 cave 路径。

### 下一步选择

- **A**：把 sheng QcomDwc3 的 PHY/电源上电搬进 QcomXnuUsbDebug（工作量大，但这是唯一能让 USB 出日志的路）；
- **B**：暂时回退到拍照（镜像 out/boot-v2-ufsfinal.tar，sha 2fd82a66…）。

当前 out/boot-v2-payload.tar 是 usblog 版（e5862b30…），可随时换回 A 或 B。
