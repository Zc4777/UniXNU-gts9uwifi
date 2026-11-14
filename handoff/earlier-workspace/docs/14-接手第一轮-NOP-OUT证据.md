# 14 · 2026-11-02 接手第一轮：把 NOP OUT 变成可读的证据

上一轮（`docs/13`）停在 `NativeUfs: root bring-up failed: NOP OUT`，只有这一行，
没有任何寄存器值——所以"UFS 控制器没上电"只是推断，不是事实。

这一轮不做修复，先做**测量**：让失败路径把固件留下的 GCC 时钟状态和完整的
UFS 传输诊断一起 panic 出来。一次刷机拿到判定所需的全部数据。

---

## 1. 改了什么

| 位置 | 改动 | 目的 |
| --- | --- | --- |
| `~/unixnu-work/ShengUfs/NativeUfs.cpp` | 新增 `snapshotGcc()`：在碰控制器之前只读记录 GCC 的 9 个寄存器 | 判断固件是否把 UFS 的时钟/电源域关掉了 |
| 同上 | `rootDiagnosticFailure()` 追加一行 `GCC gdsc=… memgdsc=… aggr=… axi=… ahb=… uni=… tx=… rx=… aux=…` | 让这 9 个值随 panic 上屏 |
| `UniXNU-gts9uwifi/board.toml` | `kernel_args += "native-ufs-diagnostics=1"` | 打开失败诊断（原来只打一行 `IOLog`） |

补丁脚本：`tools/patch-ufs-gcc-snapshot.py`（幂等，可重放）。

**没有**做任何写操作：这一版仍然只读控制器，不使能时钟、不重启链路。

## 2. 产物

```
out/boot-v2-payload.tar   100,669,440 字节
sha256  9759d392171eccc249c07e9b045a7040bf1a8e87215b6dab74fc64540fc1b299
kernel  891da772…（console cave 之前）；已过 patch-kernel-console.py
```

校验（`tools/wsl-verify-diag-image.sh`）：镜像里能搜到 `native-ufs-diagnostics`、
`UFS ROOT FAILURE`、`GCC gdsc=` 三处关键串。

## 3. 刷完应该看到什么

panic 标题是 `UFS ROOT FAILURE: NOP OUT`，正文包含：

```
stage=NOP OUT result=…
HC cap=… ver=… hcs=… hce=… db=… is=…
DMA=… UTRL=… SMMU smr=… s2cr=… cbar=… sctlr=…
CMD n=… type=… op=… lun=… ocs=… rsp=… scsi=… power=…
QUEUE rsr=… ahit=… polls=… dbSeen=… isSeen=…
FAULT global=…->… cb=…->… far=…
UIC pa=… dl=… net=… tr=… dme=…
GCC gdsc=… memgdsc=… aggr=… axi=… ahb=… uni=… tx=… rx=… aux=…
```

## 4. 判定表（拿到照片后按这个走）

| 观测 | 结论 | 下一步 |
| --- | --- | --- |
| `gdsc` bit31 = 0，或 `axi` bit31 = 1（CLK_OFF） | 固件把 UFS 时钟/电源域关了 | 写 GCC：开 GDSC、branch enable；再重试 NOP OUT |
| 时钟正常，但 `hcs` bit0（DP）= 0 | 链路没起来 | UIC `DME_LINKSTARTUP`（0x16）；必要时按 v4 PHY 序列重开 PLL |
| `hcs` DP=1，`ocs=0x0f`，`FAULT far != 0` | DMA 被 SMMU 拦了（流 ID/旁路不对） | 核对 UFS 的 SID（主线是 `apps_smmu 0x60`），修旁路 |
| `hcs` DP=1，无 fault，`UTRL=0` 或 `dbSeen=0` | 控制器没取请求 | 查 UTRLBA 写入时序 / HCE / 复位 |

## 5. 第二轮：诊断结果与改法

刷入 v1 诊断镜像后，屏上 `UFS ROOT FAILURE: NOP OUT` 的正文给出了这些事实
（照片上文字是"每个字符画两遍"，逐字段辨认后的结论）：

| 观测 | 值 | 含义 |
| --- | --- | --- |
| `CMD n=1 type=00 op=00` | NOP OUT | 驱动确实发出了探测命令 |
| `ocs=0f`、`rsp=00000000` | 从未完成 | 控制器没有回写任何 UCD |
| `QUEUE dbSeen=1` | 门铃写进去了 | 寄存器写有效 |
| `QUEUE isSeen=0` | 中断状态始终为 0 | **没有错误，也没有完成** |
| `FAULT global=0->0`、`cb=0->0` | 无 SMMU 故障 | 不是 DMA 地址/流 ID 问题 |
| `GCC gdsc=f…` | bit31=1 | UFS 电源域是**开着**的 |
| `GCC axi=00000000 ahb=00000000 aggr=00000000` | branch enable 全 0 | **时钟分支被关了** |

结论：**不是 PHY 没上电、也不是链路没起来**（HCS 低 4 位为 0xf 才能通过 `hostStopQueue`，
即 DP/UTRLRDY/UTMRLRDY/UCRDY 全为 1）。寄存器可读、门铃可写、无 DMA 故障、无中断、
命令永不完成——这是 **AXI 时钟被门控**的签名：控制器还能应答 AHB 上的寄存器访问，
但它的总线主控取不到请求、也写不回完成。

## 6. 第三版镜像：给 UFS 上电（`patch-ufs-powerup.py`）

| 改动 | 说明 |
| --- | --- |
| `gccPowerUp()` | 先 GDSC（清 `SW_COLLAPSE`，等 `PWR_ON`），再按 gcc-sm8550 的顺序打开 8 条 branch clock；每步回读 |
| `hostUic()` | UFSHCI `0x90..0x9c` 的 UIC 命令，用 IS bit16 判完成，结果取 UCMDARG2 低字节 |
| HCS.DP=0 时 | 发 `DME_LINKSTARTUP`(0x16)，最多等 20 ms 让 DP 起来，失败则 `why="link startup"` / `"link not up"` |
| 诊断 | 多打一行 `GCC2 …`（上电后的同 9 个寄存器） |

失败原因会直接进 panic 标题，**模糊照片也能认**：
`UFS ROOT FAILURE: link startup` / `link not up` / `NOP OUT`，
或者走到下一阶段（`power mode query` / `device wake` / `LUN 0 not ready`）。

镜像：`out/boot-v2-payload.tar`，sha256 `374d85c18aca7fcb6d211483cd147706…`，100,669,440 字节。

## 7. 第三版的结果：GCC 写不进去，改用 UIC 分辨病根

刷第三版后**失败点没变**（`UFS ROOT FAILURE: NOP OUT`），新增的 `GCC2` 行与上电前的
`GCC` 行**逐字段相同**：`axi/ahb/uni/tx/rx` 仍是 `00000000`。

也就是说：直接写 CBCR 的 enable 位**不被接受**（SM8550 上这些是 RPMh 投票/硬件管理的分支，
`halt_check = BRANCH_HALT_VOTED`），时钟这条路不是"写两个位"能解决的。

于是换成能一刀切开两种病根的实验——**UIC `DME_GET`**：
它走 UniPro 的 UIC 通道，**完全不碰请求列表、不需要 AXI 主控**。

| 结果 | 含义 | 下一手 |
| --- | --- | --- |
| `uic15=1/00000002`（TX lanes=2，返回 0） | 控制器、PHY、链路都活着 | 问题在 UPIU 请求路径（AXI 被门控 / UTRD 没被取） |
| `uic15=0/… rff`（超时） | 链路本身不通 | 按 `qmp-v4-kalama` 序列重新点 PHY |
| `ssu=0` 且 NOP OUT 通过 | 设备只是睡着了 | 直接进根镜像解析 |

第四版镜像（`patch-ufs-uicprobe.py`）：

| 改动 | 说明 |
| --- | --- |
| `hostUicGet()` | `DME_GET`(0x01)，读 `PA_CONNECTED_TX_LANE_COUNT`(0x15) 与 `RX`(0x16)，结果在 UCMDARG3 |
| START STOP UNIT | 0xd0 号 LU、power condition ACTIVE，在 NOP OUT **之前**发（UFS 设备在 PowerDown 下只认这条） |
| 诊断 | 多打一行 `UFSKEY uic15=… uic16=… ssu=…`（短行，糊照片也能读） |

镜像 sha256 `aa6c170e70c76b12b1fd64d71053b5b5…`。

### 7.1 第四版的结果：UIC 也不应答

照片（这一张比前几张清楚）读出：

```
UFSKEY uic15=0/00000000 rff   uic16=0/00000000 rff   ssu=…
GCC2 gdsc=… axi=00000000 ahb=00000000 uni=… aux=…01
```

**`DME_GET` 超时**——连不碰请求列表的 UIC 通道都不应答。所以不是"AXI 被门控、链路还活着"，
而是**整个控制器没有在处理任何东西**，只有 AHB 寄存器窗口还能读。

### 7.2 一个关键事实：固件里根本没有 UFS/时钟驱动

`uefi-gts9uwifi/Platforms/Samsung/gts9uwifiPkg/gts9uwifi.dsc`：

```
GTS9UWIFI_VENDOR_HW = 0
```

平台包注释写明：0 = 只装 Project Mu / Silicium 的驱动，**不装三星的 UFS、Clock、PMIC 那套**；
sheng 的 `shengPkg` 同样是 `SHENG_VENDOR_HW = 0`。也就是说：

- 这台机器上 **ABL 之后没有任何固件代码碰过 UFS**（Mu-Silicium 的 UFSDxe/ClockDxe 都没进 FV）；
- sheng 的机器能跑起来，是因为它的 ABL 交接时把 UFS 留在了工作状态；
- 三星的 ABL 显然在交接前把 UFS 关掉/复位了，**内核是上电后第一个碰它的代码**。

这也解释了 `HCS=…0f`、`HCE=1` 却什么都不处理：那是 ABL 留下的**残留状态**，区块本身已经不在工作。

### 7.3 第五版镜像：先释放复位，再打一次控制器

| 改动 | 说明 |
| --- | --- |
| `GCC_UFS_PHY_BCR`（0x77000）写 0 | 释放 UFS 区块复位；被 reset 按住的区块正是"寄存器能读、后面全死"的样子 |
| 强制 GDSC | 两个域都无条件清 `SW_COLLAPSE` 并等 `PWR_ON`（不再"看着是开的就跳过"） |
| `0x52024 = 0` | 清 `GDSC_SLEEP_ENA_VOTE`（主线 gcc-sm8550 就是这么做的，防止域在睡眠时被自动收起） |
| `GCC3 gpll0=…` | 读 GPLL0 的 enable（0x52018）；**GPLL0 一定在跑**，读不到 1 就说明我们的 GCC 窗口地址是错的 |
| HCE 0→1 | UIC 仍失败时做一次 UFSHCI 主机控制器复位，再探一次 `UFSKEY2` |

镜像 sha256 `5b502ecbea2d44a4d5b2c6f65a6aaf18…`。

### 7.4 第五版的结果：区块真的出复位了

失败点变了，而且变得很说明问题：

```
UFS ROOT FAILURE: controller not ready for takeover
stage=SMMU and request list
HC  hcs=00000000 hce=…11
GCC2  axi=…1 ahb=…33 uni=…1 tx=…1 rx=…1 aggr=…1     ← 上电前这一行是 0
GCC3  gpll0=00000000 sleepvote=00000000
```

三件事：

1. **GCC 的写现在生效了**（branch enable 不再是 0，`0x52024` 的写入也读得回来）——
   之前写不进去，就是因为 **`GCC_UFS_PHY_BCR` 把整个区块按在复位里**；
2. **HCS 从 ABL 残留的 `0xf` 掉成 `0x0`**——控制器现在是"真·刚复位"，链路没起来；
3. 于是 `hostStopQueue` 按规矩拒绝：`controller not ready for takeover`。

这个拒绝是我们自己造成的：那唯一一次 `DME_LINKSTARTUP` 在**诊断用的 HCE 0→1 之前**跑的，
HCE 一复位就把刚起来的链路又按下去了。

### 7.5 第六版镜像：按 Linux 的顺序重排

`patch-ufs-bringup-order.py` 把整段换成真正的上电序：

```
释复位(BCR) → GDSC → branch clocks
  → HCE 0→1（控制器复位）
  → UIC DME_LINKSTARTUP
  → 等 DP/UTRLRDY/UTMRLRDY/UCRDY（HCS&0xf == 0xf）
  → UIC DME_GET（信息）
  → 之后才是 hostStopQueue / NOP OUT
```

失败原因仍然直接进 panic 标题，一眼能分：
`link startup timeout`（UIC 根本没完成）/ `link startup`（UIC 回错，码在 `UFSBRING uic=`）/
`link not up`（链路起来了但 DP 没上）/ 或者走到 `NOP OUT` 之后。

新增一行 `UFSBRING hce=… hcs=… hcs2=… uic=…`。
镜像 sha256 `969edae2f48f282d2d5e438bc3076230…`。

**如果 `link startup` 失败或超时**，就说明 PHY 也随 BCR 一起被复位了（PLL 配置没了），
下一步是照主线的 `qmp_ufs_offsets_v6` + `sm8550_ufsphy_{serdes,tx,rx,pcs}` 表把 PHY 点起来
（这些表已经从 `drivers/phy/qualcomm/phy-qcom-qmp-ufs.c` 取到，见 §9）。

### 7.6 第六版的结果：就是 PHY

```
UFS ROOT FAILURE: link startup timeout
stage=link startup
HC        cap=00000000 ver=00000000 hcs=00000000 hce=…11  is=0
GCC2      axi=…1 ahb=…33 uni=…1 tx=…1 rx=…1 aux=…1 aggr=…1   ← 时钟是开的
GCC3      gpll0=00000000 sleepvote=00000000
UFSBRING  hce=00000011 hcs=00000000 hcs2=00000000 uic=ffffffff
```

时钟已经开、区块已经出复位，但 **`CAP` 都读成 0、`DME_LINKSTARTUP` 永远不完成**：
控制器的核心时钟来自 PHY（tx/rx symbol），PHY 随 BCR 一起被复位、又从来没人配过，
所以整块是"寄存器窗口能读、核心逻辑没时钟"。

### 7.7 第七版镜像：把 PHY 点起来（`patch-ufs-phy.py`）

照主线 `qcom,sm8550-qmp-ufs-phy`（QMP v6 布局）在驱动里补上 PHY 初始化：

| 步骤 | 说明 |
| --- | --- |
| TCSR `0x1fc0000+0x15110/0x15104` 置 bit0 | 打开 UFS / UFS-PAD 参考时钟（主线把这两个叫 `qcom,sm8550-tcsr` 的 clockref） |
| PCS `0x404` 置 bit0 | power on（该寄存器低有效） |
| serdes 11 项 + g4 overlay 9 项 | `0x1d80000+0x0000` |
| tx 2 项 + g4 1 项，两条 lane | `+0x1000` / `+0x1800` |
| rx 11 项 + g4 1 项，两条 lane | `+0x1200` / `+0x1a00` |
| pcs 4 项 + g4 3 项 | `+0x0400` |
| 清 PCS `SW_RESET`、置 `PHY_START` | 放出 SerDes |
| 轮询 PCS `READY_STATUS` bit0 | 10 ms；结果进 `UFSPHY ready=…` |

上电序变成 `GCC → PHY → HCE 复位 → DME_LINKSTARTUP → 等 HCS`。
新的失败串：`phy not ready`（PHY 起不来，看 `UFSPHY` 的 ready/clkref）。

镜像 sha256 `6f295e668449764245264a8130ad4837…`。

### 7.8 第七/八版的结果：链路真的起来了，但 UIC 完成位一直看错

PHY 那一版：`UFSPHY ready=… ok=1`——**PLL 锁上了**，主线 v6 布局是对的。

`UFSTRACE` 那一版（四点跟踪）更关键：

```
cap = 3358…/3358…/3358…/3358…     ← 四个点完全一样，我们的上电没碰坏控制器
hcs = …/…/…/0000000000000000      ← 只有 HCE 0→1 之后变 0，且再也不回来
```

于是去掉 HCE 复位，直接在固件留下的控制器上点 PHY + 发 link startup。结果：

```
UFS ROOT FAILURE: NOP OUT            ← 不再是 link startup 超时
hcs=…0f  hcs2=…0f  uic=ffffffff
IS  = 0x44                            ← UIC_ERROR(0x4) | UIC_HIBERNATE_ENTER(0x40)
```

**链路起来了**（HCS 低 4 位 0xf：DP + 两个队列 + UIC 都就绪），`hostStopQueue` 通过，
NOP OUT 被真正提交（`CMD n=1 ocs=0f db=1`），但设备不回话。

同一次 dump 里露出了真正的大坑：**UIC 命令的完成位一直等错了**。
`include/ufs/ufshci.h` 里写得很清楚：

```
UIC_COMMAND_COMPL   0x400  (bit 10)
UIC_ERROR           0x4
UIC_HIBERNATE_ENTER 0x40
```

驱动里等的是 `1 << 16`，那是 `CONTROLLER_FATAL_ERROR`——**永远不会由 UIC 命令置起**。
所以从第一版开始，所有 `DME_GET` / `DME_LINKSTARTUP` 都被误判成"超时"，
`UFSKEY rff`、`UFSBRING uic=ffffffff` 全是假的。

### 7.9 第八版镜像：修 UIC 完成位 + 唤醒 HIBERN8

| 改动 | 说明 |
| --- | --- |
| `hostUic()` 轮询 `0x400 \| 0x4` | 正确的完成/错误位，完成即清 |
| link startup 之后 | 若 `IS` 有 `UIC_HIBERNATE_ENTER(0x40)`，发 `DME_HIBERNATE_EXIT`(0x18) |
| 诊断 | 多打一行 `UFUHIB exit=…` |

`IS=0x44` 正好说明链路自己进了 HIBERN8——这也解释了为什么"链路 up、设备却不回 NOP OUT"：
设备在低功耗态，需要 host 主动 `HIBERNATE_EXIT`（我们之前那条 `START STOP UNIT` 发不出去，
因为链路在打盹）。

镜像 sha256 `872a1ecc74181c8f254d2e0d75eed3b4…`。

### 7.10 第八版的结果：UIC 通了，但 MIB 参数又错了

```
UFSKEY  uic15=1/00000000 r00   uic16=0/00000000 r00   ssu=…
UFUHIB  exit=ffffffff
```

好消息：**`uic15=1`、`r00`——`DME_GET` 真的完成了，返回码 0**。UIC 通道原来是好的，
之前所有"超时"都是完成位看错造成的。

坏消息：返回的**值是 0**。原因在 `ufshci.h` 的编码宏：

```c
#define UIC_ARG_MIB_SEL(attr, sel)  ((((attr) & 0xFFFF) << 16) | ((sel) & 0xFFFF))
#define UIC_ARG_MIB(attr)           UIC_ARG_MIB_SEL(attr, 0)
```

属性号要放在**高 16 位**。我们传的是裸的 `0x15`，等于"属性 0、选择子 0x15"，
于是 `DME_GET` 成功返回了属性 0 的值 0。

`UFUHIB exit=ffffffff` 说明 `DME_HIBERNATE_EXIT` 那次也超时了（当时还不知道
`HCS.UIC_COMMAND_READY` 要检查）。

### 7.11 第九版镜像：正确的 MIB 编码 + 有条件唤醒

| 改动 | 说明 |
| --- | --- |
| `DME_GET(0x0015 << 16)` / `(0x0016 << 16)` | 真正读 `PA_CONNECTED_TX/RX_LANE_COUNT`，返回值应为 2 |
| `DME_HIBERNATE_EXIT` 前置条件 | `IS.HIBERNATE_ENTER` **且** `HCS.UIC_COMMAND_READY(0x08)` |
| UIC 超时 | 200 ms → 500 ms |

镜像 sha256 `a12a6aa5151167b9c1b6aa45b14b4210…`。

### 7.12 第九版的结果：UIC 完全通了，但属性号又猜错了

```
UFSKEY  uic15=1/00000000 r00   uic16=1/00000000 r00
```

**两条 `DME_GET` 都成功完成**（`ok=1`、返回码 `0`）——UIC 通道到此彻底验证通了。
值仍然是 0，因为 `0x15`/`0x16` 根本不是 PA 属性：`include/ufs/unipro.h` 里 PHY Adapter
的属性在 **0x15xx** 段：

```
PA_ACTIVETXDATALANES     0x1560
PA_CONNECTEDTXDATALANES  0x1561
PA_CONNECTEDRXDATALANES  0x1581
PA_PWRMODE               0x1571
PA_TXGEAR                0x1568
```

`0x0015` 恰好是 `TX_HS_PRESHOOT_SETTING_CAP`（合法的 M-RX 属性），所以返回 0 且成功。

### 7.13 第十版镜像：真属性 + 单宽 panic

| 改动 | 说明 |
| --- | --- |
| `DME_GET` 改查 `0x1561/0x1581/0x1571/0x1568` | 新增 `UFSLINK tx=… rx=… pwr=… gear=…` 一行 |
| `osfmk/kern/printf.c` | `consdebug_putc` 在 `PE_kputc == console_write_unbuffered` 时不再重复画：**panic 屏从此单宽** |

关于"每个字符写两遍"的结论：这台机器没有可用 UART，`PE_init_kprintf()` 里
`serial_init()` 失败会把 `PE_kputc` 退成 `console_write_unbuffered`；而 panic 走的
`consdebug_putc()` 先 `console_write_char(c)` 再 `PE_kputc(c)`，于是同一字符画两次
（`ok` → `ookk`）。普通日志走 `conslog_putc()` 只有一条路，所以 kext 那几行是单的。

镜像 sha256 `55bce15d34f18c1f309933f4f29c935c…`。

### 7.14 第十版的结果：链路确认是活的，但 NOP OUT 根本没跑

单宽输出之后这张照片第一次把每个字段都读清了：

```
UFSKEY   uic15=1/00000002 r00   uic16=1/00000002 r00
UFSLINK  tx=2 rx=2 pwr=11 gear=05
UFSBRING hce=00000001 hcs=0000010f hcs2=0000010f uic=01
UFSPHY   ready=0000000d clkref=00000001 ok=1
CMD      n=1 type=01 op=1b lun=d0 ocs=0f
```

三件大事：

1. **链路彻底确认是活的**：两条 lane 连着（tx=2 rx=2）、`PA_PWRMODE=0x11`（fast mode）、
   `PA_TXGEAR=5`；PHY ready、UIC 收发正常、HCS=0x10f（DP + 两队列 + UIC 全就绪）。
   走到这里，"UFS 上不了电"这个问题**已经解决了**；
2. **但 panic 标题写的是 `NOP OUT`，记录下来的命令却是 `op=1b lun=d0`（START STOP UNIT）**：
   说明 NOP OUT 根本没执行；
3. 原因是**我们自己埋的雷**：NOP OUT 之前那段"唤醒"的 SSU 超时后，
   `hostSubmit()` 把传输标记成 quarantined（DMA 安全设计），紧接着的 NOP OUT 直接
   拿到 `kIOReturnNotReady`，于是 `why="NOP OUT"`——标题骗了我们一整轮。

### 7.15 第十一版镜像：把两处 SSU 都拿掉

| 改动 | 说明 |
| --- | --- |
| 删掉 NOP OUT **之前**的 SSU | 它只会把传输打毒，让真正的探针跑不起来 |
| 删掉 power query 之后的 SSU | 同理；设备如果答得出 NOP OUT 就已经醒了 |
| power query 改为"尽力而为" | 失败不再中止 bring-up |

新顺序：`链路 up → NOP OUT（真正的传输测试）→ power query（仅记录）→ TEST UNIT READY`。

镜像 sha256 `ededc27898f48ead90e0333f2c60ed45…`。

### 7.16 第十一版的结果：控制器根本没去取请求

SSU 拿掉后，终于轮到 NOP OUT 本体，它超时了——但 dump 里有一处决定性的细节：

```
CMD   n=1 type=00 op=00 lun=00 ocs=0f        ← 这次真的是 NOP OUT
QUEUE rsr=1 ahit=0 polls=11348 dbSeen=1 isSeen=4
HC    ... db=00000001                        ← 失败之后门铃位**还是 1**
```

UFSHCI 规定：控制器取走 UTRD 时会清掉 `UTRLDBR` 的对应位。失败之后读出来还是 1，
说明**控制器从来没有去内存取过这条请求**——不是"设备不回话"，是主机侧根本没发出去。

旁证：`FAULT global=0->0`、S2CR 的 stage 1 是关的（`sctlr=0`），内存是可访问的；
如果取指失败于 SMMU，GFSR 会亮。所以卡在"总线主控取不到请求"。

而能取请求的前提是 **UFS AXI 时钟在跑**。`gcc-sm8550.c` 里
`gcc_ufs_phy_axi_clk_src` 的父时钟是 **GPLL0**，而我们的 dump 一直显示：

```
GCC3 gpll0=00000000
```

**GPLL0 是关的**——因为这台机器的固件里没有 ClockDxe，从来没人给它投过票。
UIC 走的是 AHB/APB 那一侧，所以能通；AXI 主控没有时钟，所以取不了请求。

### 7.17 第十二版镜像：把 GPLL0 打开

| 改动 | 说明 |
| --- | --- |
| `gccPowerUp()` 里置 `0x52018` bit0 | GPLL0 的 enable（`gcc_gpll0.clkr.enable_reg`，与 GPLL4/7/9 共用这个投票寄存器） |
| 回读轮询 | 确认投票位留住 |

如果 GPLL0 起来了，`GCC3` 行会变成 `gpll0=00000001`；如果之后 `db=00000000`（门铃被取走），
就说明控制器终于开始取请求了。

镜像 sha256 `d050a6aa6e43197c272f109cd192e9ca…`。

## 8. 参考（硬件事实）



- 三星出厂 dts：PHY 是 `qcom,ufs-phy-qmp-v4-kalama`（`references/raw/gts9uwifi_eur_open_w00_r03.dts:3328`）；
- UFS host 节点带 `resets = <&gcc GCC_UFS_PHY_BCR>`、`reset-gpios = <&tlmm 0xd2 1>`；
- 主线 `sm8550.dtsi`：`iommus = <&apps_smmu 0x60 0x0>`，8 条时钟，
  其中 `ref_clk` 来自 **`tcsr TCSR_UFS_PAD_CLKREF_EN`**——参考时钟使能位在 TCSR，
  不在 GCC；PHY 没有参考时钟时链路永远不会 up。



## 9. 主线 PHY 数据（下一步直接用）

来自 drivers/phy/qualcomm/phy-qcom-qmp-ufs.c（qcom,sm8550-qmp-ufs-phy）：

`
qmp_ufs_offsets_v6:  serdes = 0x0000, pcs = 0x0400, tx = 0x1000,
                     rx = 0x1200, tx2 = 0x1800, rx2 = 0x1a00     （PHY 基址 0x1d80000）
`

初始化顺序（qmp_ufs_phy_calibrate）：

1. assert ufsphy reset（来自 UFS host 的 #reset-cells，不是 GCC）；
2. 依次写 serdes / tx / rx（两条 lane）/ pcs 表；
3. deassert reset；
4. 清 PCS SW_RESET，置 SERDES_START；
5. 轮询 PCS_READY_STATUS 的 bit0，10 ms 超时。

需要的表：sm8550_ufsphy_serdes(11 项)、sm8550_ufsphy_tx(2)、sm8550_ufsphy_rx(13)、
sm8550_ufsphy_pcs(4)，加上可选的 *_g4_* / *_g5_* overlay。
寄存器名→偏移的映射在 phy-qcom-qmp-qserdes-txrx-ufs-v6.h 与
phy-qcom-qmp-pcs-ufs-v6.h 里，需要时按名字查表生成 {offset, value} 数组。

