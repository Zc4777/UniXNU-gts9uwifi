# 15 · 2026-11-02 接手第二轮：UFS 从"NOP OUT 失败"走到"链路已通、卡在 AXI 时钟源"

接手时（`docs/13`）的状态是：内核完整启动、`NativeUfs` 报到，但
`root bring-up failed: NOP OUT`，一行日志、零个寄存器值。
这一轮用 **11 次刷机**把每一个猜测变成了读数。设备硬件没有动过（`userdata` 里的 `SHNGROOT` 还在）。

---

## 1. 一句话结论

**UFS 的 PHY 和链路已经真的起来了**（两条 lane、HS-G5、设备在线、UIC 收发正常），
**控制器却取不到内存里的请求**——因为 UFS AXI 时钟的源 PLL（GPLL0）关着，
而正常世界写不动那个投票位。固件里没有任何时钟驱动（`GTS9UWIFI_VENDOR_HW = 0`），
所以没有任何人替它投过票。

---

## 2. 这一夜每次刷机证明了什么

| # | 镜像 | 结果 | 推翻/确立的判断 |
| --- | --- | --- | --- |
| 1 | GCC 快照 + 诊断 | `NOP OUT`，拿到 cap/hcs/ocs | 不再是"猜"，有寄存器了 |
| 2 | UIC DME_GET 探测 | `rff`（超时） | ❌ 误判：完成位等错了（见 #9） |
| 3 | 释放 BCR + 强制 GDSC | `controller not ready` | 区块确实被 BCR 按着；branch 写进去生效了 |
| 4 | PHY 初始化 | `link startup timeout` | PHY 表写对了（后来 `ok=1`） |
| 5 | 四点 CAP/HCS 跟踪 | cap 四点相同、HCS 只被 HCE 复位清零 | **HCE 复位是自杀**，去掉它 |
| 6 | 去掉 HCE 复位 | 回到 `NOP OUT`，`HCS=0x10f` | 链路起来了 |
| 7 | 修 UIC 完成位（0x400） | `uic15=1` | UIC 通道一直是好的 |
| 8 | MIB 编码（<<16） | `uic15=1/0 r00` | 属性号 0x15 不对，HIBERN8 唤醒超时 |
| 9 | 真 UniPro 属性 + 单宽输出 | `tx=2 rx=2 pwr=11 gear=05` | **链路确认活的**；命令记录显示超时的是 SSU 不是 NOP |
| 10 | 去掉两处 SSU | `CMD op=00 ocs=0f`、`db=1` | **控制器根本没取请求** |
| 11 | 打开 GPLL0（0x52018 bit0） | `gpll0=0` 仍然 | 投票位写不进去 |
| 12 | 固件启用时钟/UFS 驱动 | 源码已改，工具链卡住 | 见 §5 |

顺带解决的两个"测量工具"问题：

- **panic 每字符写两遍**（`ok` → `ookk`）：没有 UART 时 `PE_init_kprintf()` 把 `PE_kputc`
  退成 `console_write_unbuffered`，而 `consdebug_putc()` 先 `console_write_char()` 再
  `PE_kputc()` —— 同一条路画两次。已修（`tools/patch-console-doubleprint.py`）；
- **照片可以读了**：单宽之后 14 行短文本，一眼能读，不用再放大猜。

---

## 3. 现在的确切卡点（证据链）

最后一张 dump（第十二版）：

```
HC  cap=3587031f ver=00000400 hcs=0000010f hce=00000001 db=00000001 is=00000004
CMD n=1 type=00 op=00 lun=00 ocs=0f
QUEUE rsr=1 ahit=0 polls=11312 dbSeen=1 isSeen=4
UFSKEY  uic15=1/00000002 r00   uic16=1/00000002 r00
UFSLINK tx=2 rx=2 pwr=11 gear=05
UFSPHY  ready=0000000d clkref=00000001 ok=1
GCC3    gpll0=00000000 sleepvote=00000000
```

推理链：

1. `hcs=0x10f` → DP + UTRLRDY + UTMRLRDY + UIC_READY 全就绪；
2. `uic15=1/2` → UIC 命令走通，`PA_CONNECTEDTX_LANES=2`，链路对面确实有设备；
3. `tx=2 rx=2 gear=05` → 两条 lane、HS-G5，PHY 与链路完全正常；
4. `db=00000001`（**失败之后**读） → UFSHCI 规定取走 UTRD 会清门铃位，它没清 →
   **控制器从来没有取过请求**；
5. `FAULT global=0->0`、S2CR stage 1 关闭 → 不是 SMMU 拦的；
6. `gpll0=00000000` → UFS AXI 时钟的源 PLL 没开；内核写 `0x52018` bit0 不生效。

所以不是"设备不回话"，是**主机侧发不出去**，缺的是 AXI 主控时钟。

---

## 4. 两条可走的路

### A. 固件路线（用户选定，源码已改好）

让 UEFI 用 RPMh/NPA 正经投票、由 `UFSDxe` 初始化控制器，再把活着的控制器交给内核
（sheng 的手机就是这样）。

已做的改动（`uefi-gts9uwifi/`）：

- `gts9uwifi.dsc` 新增开关 **`GTS9UWIFI_UFS_HW = 1`**；
- `Include/DXE.inc` 把 14 个驱动从 `GTS9UWIFI_VENDOR_HW` 挪到 `GTS9UWIFI_UFS_HW`：
  `ShmBridgeDxe`、`ScmDxeCompat`、`TzDxeLA`、`ChipInfoDxe`、`PlatformInfoDxe`、
  `HALIOMMUDxe`、`RpmhDxe`、`NpaDxe`、`PwrUtilsDxe`、`CmdDbDxe`、`ICBDxe`、`SmemDxe`、
  `ClockDxe`、`UFSDxe`。**不含** DisplayDxe / CPRDxe，也不含 PMIC/USB/充电那套。

**工具链现状（这是唯一的阻塞）**：

- WSL 里没有 pip → 已用 `get-pip.py --break-system-packages` 装好；
- `edk2-pytool-extensions 0.31.3` 等依赖已装（`pip-requirements.txt`）；
- `DeviceBuild.py --setup -t DEBUG` 成功（子模块就位）；
- `--update` 失败在 **`mu_nasm` 需要 Mono**；
- 构建因此停在 `RuntimeError: External Dependencies ... out of date`。

**下一步（预计 10 分钟）**：

```bash
# 1) 装 mono（需要能 sudo 的密码）
sudo apt-get install -y mono-devel
# 2) 重新 update + build
export PATH="$HOME/.local/bin:$PATH"
cd ~/unixnu-work/uefi-sheng
python3 Platforms/Samsung/gts9uwifiPkg/DeviceBuild.py --update -t DEBUG
python3 build_uefi.py -d gts9uwifi -r DEBUG
# 3) 重打 boot.img（会自动用新 FV）
bash /mnt/f/Tab\ S9\ Ultra\ WIFI/tools/wsl-pad24-build.sh
```

风险：gts9wifi 的 dsc 注释警告过"ClockDxe 一起来会熄屏"。真熄屏的话，内核输出也看不见，
但 **Odin 照样能刷回**（`out/boot-stock.tar`）。可以先用 `tools/wsl-state-snapshot.sh`
记下当前状态，再刷实验镜像。

### B. 内核路线（如果 A 被工具链或黑屏卡死）

要让 AXI 时钟活过来，只有两条：

1. 让内核走 RPMh 投票（需要在 XNU 里实现 RSC/BCM 访问，工作量大）；
2. 直接配置 `gcc_ufs_phy_axi_clk_src` 的 RCG（分频/选择子），并且给它一个**本来就在跑**的父 PLL
   （GPLL4/GPLL9 也在 `0x52018` 里投票，同样写不动，但可能本来就开着——需要先测）。

---

## 5. 这一轮新增/修改的代码

**ShengUfs 驱动**（`~/unixnu-work/ShengUfs`，未回灌上游）：

| 文件 | 改动 |
| --- | --- |
| `NativeUfs.cpp` | `snapshotGcc`/`gccPowerUp`（BCR 释放、GDSC、branch、GPLL0 投票）、`hostUic`/`hostUicGet`（正确的完成位 + MIB 编码）、`phyInit`（QMP v6 全表）、bring-up 重排（GCC→PHY→链路→NOP OUT）、去掉两处 SSU、`UFSKEY/UFSLINK/UFSPHY/GCC2/GCC3/UFSTRACE/UFSPHY/UFUHIB` 诊断行 |
| `GccUfs.h` | 补 `GCC_UFS_PHY_BCR` |

**内核源码补丁**：`osfmk/kern/printf.c`（panic 双写）。

**工具**（都在 `tools/`，全部幂等、可重放）：

```
patch-ufs-gcc-snapshot.py     GCC 快照
patch-ufs-powerup.py          GDSC + branch + UIC
patch-ufs-bringup-order.py    上电序重排
patch-ufs-phy.py              QMP v6 PHY 初始化（表 + TCSR clockref）
patch-ufs-uicfix.py           UIC 完成位 + HIBERN8 唤醒
patch-ufs-mib.py              UIC MIB 参数编码
patch-ufs-unipro-attr.py      真 UniPro 属性（0x15xx）
patch-ufs-drop-ssu.py         去掉 power query 之后的 SSU
patch-ufs-drop-wake.py        去掉 NOP OUT 之前的 SSU
patch-ufs-gpll0.py            GPLL0 投票（未生效，保留作记录）
patch-console-doubleprint.py  panic 单宽
patch-uefi-ufs-subset.py      固件只挑时钟/UFS 驱动
wsl-build-uefi-ufs3.sh        固件构建（缺 mono）
```

---

## 6. 产物

| 文件 | 说明 |
| --- | --- |
| `out/boot-v2-payload.tar` | 最新镜像（第十二版：GPLL0 尝试） |
| `out/boot-stock.tar` | 回退用原厂 boot |
| `out/boot-v2-*.tar` | 各阶段存档（每版都在） |
| `docs/14-接手第一轮-NOP-OUT证据.md` | 这一夜逐版的读数与判定表 |

**当前 `out/boot-v2-payload.tar` sha256 前缀**：`fa0c927a…`（第十四版：固件已带时钟/UFS 驱动）。

### 6.1 固件路线已落地（2026-11-02 13:57）
工具链补齐之后（`mono-devel` + `get-pip.py` + `edk2-pytool-extensions`），
**必须用 `unixnu build firmware` 而不是直接跑 `build_uefi.py`**——前者会把
`UniXNUPkg` 放进 UEFI 树并设好 `PACKAGES_PATH`，后者会卡在 Mu 的 OverrideValidation。

```bash
cd ~/unixnu-work/UniXNU
./unixnu build firmware -D ../UniXNU-gts9uwifi --uefi ../uefi-sheng
```

产物验证（`FVMAIN.Fv` 从 5.5 MB 涨到 6.5 MB，字符串确认）：

```
UFSDxe 2   ClockDxe 2   RpmhDxe 2   gcc_ufs_phy_axi_clk 2
```

也就是 `ClockDxe` 的时钟名表（含 `gcc_ufs_phy_axi_clk`）和 `UFSDxe` 都进了固件。
下一次启动时，UEFI 会用 RPMh 给 GPLL0 和 UFS 时钟投票、由 `UFSDxe` 初始化控制器和 PHY，
内核接管时应当直接看到 `gpll0=1`、门铃能被取走。


---

## 7. 最后一段（14:15 之后）：时钟链路的真相

固件路线被 TEE 堵死之后，回到内核侧继续挖，最后两张图给出了明确的时钟链条：

`
UFSCLK cbc=00000001 rcg=00000000 pllvote=00000001 pll4=00000000
GCC3   gpll0=00000001 sleepvote=00000000
`

1. **pllvote bit0=1、gpll0=1** —— GPLL0 的投票其实**写得进去**。
   之前那版读 0，是因为写的时候 GCC_UFS_PHY_BCR 还按着区块；顺序理顺之后就生效了。
   也就是说"正常世界不能投票"这个结论**是错的**；
2. cbc=00000001 —— AXI 分支使能、CLK_OFF 清零；
3. cg=00000000 —— 但 gcc_ufs_phy_axi_clk_src（ x77030）**从来没被配置**：
   父选择子 0、分频 0，分支使能了也没有源可传。

于是按主线 clk-rcg2 的 CFG 布局尝试写 (src=1, div=4) = 0x00000103，回读得到 ** x00000002** ——
写入只留下了 bit1，说明这颗 SoC 上这个 RCG 的字段布局/可写位与主线 clk-rcg2 的假设**不一致**
（很可能要按 kalama/三星下游的 clk-rcg2 定义来写，或者干脆走 RCG_CMD_RCGR 的
"update bit" 时序：置 update → 写 → 清 update）。

### 下一步要做的事（按优先级）

1. **拿到三星/高通下游的时钟序列**：LineageOS 的 gts9uwifi 内核里有 drivers/clk/qcom/clk-rcg2.c
   与 gcc-kalama.c（对应 SM8550），照它的 CFG 位定义和 RCG_CMD_RCGR 的 update 时序写一遍，
   这是最可能一次打通的；
2. 若 RCG 仍写不动，再考虑 gcc_ufs_phy_ice_core_clk_src(0x77080) 这类同族 RCG 做对照实验，
   读出"已知可用"的 RCG 的 CFG 值作为模板；
3. 如果这条路也堵死，就转 **root-image / imageboot**（不依赖任何存储驱动）。

### 这一段的净结论

- PHY、链路、UIC、控制器寄存器、门铃、GPLL0 投票——**全部已确认可用**；
- 唯一剩下的是 **一个 RCG 寄存器的正确写法**（ x77030），而且我们已经知道它现在的值、
  写进去后留下的位、以及它必须挂到 GPLL0_MAIN；
- 这不是架构问题，是寄存器文档问题，属于"查对位定义就能收尾"的量级。

**最后镜像**：out/boot-v2-payload.tar sha256 前缀 cebe92a9…（会尝试写 0x77030）。

---

## 8. 时钟链条打通，但请求还是没被取走（14:21）

按 clk-rcg2.c 的正确时序（CMD_RCGR 在 +0x0、CFG 在 +0x4、CMD_ROOT_EN/CMD_UPDATE
握手）重写之后：

`
UFSCLK cbc=00000001 cfg=00000107 pllvote=00000001 cmd=00000000
`

- cfg=0x0107：父时钟 = GPLL0_MAIN(1)<<8、hid=7（ate = parent*2/(hid+1) = /4）——**RCG 配上了**；
- cmd=0：root-enable 已清、update 已完成；
- pllvote=1、cbc=1：PLL 投票和 AXI 分支都在。

也就是说 **UFS AXI 时钟链路上的每一环现在都已就位**（BCR 释放 → GDSC → branch → GPLL0 → RCG）。

但 HC ... db=00000001 仍然没变：**控制器依旧没有从内存取走 UTRD**。

### 剩下的两个嫌疑（按可能性排序）

1. **SMMU 的流匹配被固件条目"挡在前面"**：我们把自己那条 SMR 放在空槽（slot=104），
   而 SMMU 用的是**索引最小的匹配项**。固件在 ABL 阶段很可能也为 SID  x60 配过一条
   （指向早已失效的页表），它索引更小 → 我们的 bypass 根本没生效 → UTRD 取指失败但
   SMMU 没报 fault（stage1 关着时表现为"读到垃圾"而不是 fault）。
   验证/修复：把我们的 SMR/S2CR 写到**索引 0**（或先把所有匹配  x60 的条目清掉）。
2. **请求列表所在的物理地址对 UFS 主控不可读**：我们用的是内核分配的  xc3909000；
   固件自己的 UTRL 区域（原 UTRLBA）是控制器**证明过能读**的内存。把 UTRD 放到那块
   区域再试，能直接区分"地址问题"还是"控制器问题"。

这两条都是一次刷机可判定的实验，而且都不需要再动 PHY/链路/时钟。

### 8.1 实验 B：用固件原来的 UTRL 区域 → 内核 abort（已回退）

把 UTRLBA 指的固件区域映射进来当请求列表，结果：

`
panic(cpu 0 caller 0xfffffff007a194ac): Unaligned kernel data abort
far: 0xfffffff68fb5e040
`

ar 是个内核虚拟地址，不是固件那块物理地址——说明那片内存早就被内核收编了，
映射过去踩到了内核自己的页。**已回退**：DMA 缓冲区恢复成内核分配，RCG 编程保留。
恢复后的镜像：out/boot-v2-rcg2-good.tar（sha256 e4715ba…）。

### 8.2 剩下的方向（下次接着做）

1. **对照工作内核的队列启动时序**：从 kernel-samsung-gts9wifi
   （ndroid13-5.15-halium）取 drivers/ufs/host/ufshcd.c 与 ufs-qcom.c，
   逐条比对 ufshcd_hba_enable / ufshcd_link_startup / ufshcd_make_hba_operational
   里对 UTRLBA、UTRLRSR、HCE、UIC 的写入顺序与等待条件，找出我们少的那一步；
   这一步不需要设备，可以离线做完再刷；
2. SMMU：虽然"重复条目"已被驱动自身的冲突检测排除，但可以对照工作内核
   pps_smmu 的 DT 配置（iommus = <&apps_smmu 0x60 0x0>）确认 SID 与 stream 匹配方式；
3. 若都不成，转 root-image，不再耗在存储上。

---

## 9. 收尾：控制器取指这一步，卡在"固件交接态"（14:32）

最后两个实验把能查的都查完了：

| 实验 | 结果 | 结论 |
| --- | --- | --- |
| 完整 HCE  →1 循环（时钟已全部就位） | HCS 变 0、CAP 也变 0，不再回来 | **控制器不接受 OS 侧复位**（两次独立实验一致，一次时钟死一次时钟活） |
| 只补 UTMRLRSR(0x80)=1（按 ufshcd 顺序先 0x80 后 0x60） | 回到 NOP OUT，db 仍是 1 | 这一位不是缺口 |

最终状态（也就是这一夜能稳定达到的位置）：

`
HC       cap=3587031f ver=00000400 hcs=0000010f hce=00000001 db=00000001
UFSKEY   uic15=1/00000002 r00   uic16=1/00000002 r00
UFSLINK  tx=2 rx=2 pwr=11 gear=05
UFSCLK   cbc=00000001 cfg=00000107 pllvote=00000001 cmd=00000000
UFSPHY   ready=0000000d clkref=00000001 ok=1
`

**除了"控制器从内存取一条 UTRD"这一动作，其余每一环都有读数证明是好的。**

### 为什么不再继续猜

db 位在失败后仍为 1，说明 UTP 引擎从未取指。而：

- 时钟链已完整（BDC/GDSC/branch/GPLL0/RCG 全部验证）；
- SMMU 没有重复条目（驱动自身会拒绝，且从未报 conflicting UFS stream mapping）；
- 内存可达性无法用"换地址"验证（用固件区域会踩到内核页而 abort）；
- 控制器不能复位（复位即死）。

剩下的可能都需要**固件侧的状态**（ABL 交接时给 UTP 引擎留下的某个门/保险丝状态），
这不是再猜一个寄存器能解决的。下次要么拿到三星 ufs-qcom 的 vendor 初始化序列
（需要 SCM，而自编 UEFI 过不了 TEE），要么换路线。

### 下次的三个入口

1. **root-image / imageboot**：完全绕开存储，sd/kern/imageboot.c 走 payload 里的根镜像；
2. **对照 vendor 初始化**：若能拿到三星 ufs-qcom.c 的 ufs_qcom_hw_init/phy_init 全序列
   （LineageOS 内核里有，但运行它需要 TEE 权限），看是否有关键的一次性写入；
3. **HCE 之前的状态保存/恢复**：把  x00..0xA0 的控制器寄存器在复位前快照、复位后回写，
   看能否"骗过"控制器（属于逆向手段，风险高）。

### 这一夜的产出

- docs/14：逐版读数与判定表（11 版）；
- docs/15：本条（第二轮总结 + 时钟链打通全过程）；
- 	ools/patch-ufs-*.py：全部可重放的补丁（GCC/PHY/UIC/RCG2/…）；
- out/boot-v2-*.tar：每个关键节点的镜像存档。

**当前镜像** out/boot-v2-payload.tar sha256 前缀 556c4e78…。

### 9.1 又试了两条（14:44–14:54），仍然 db=1

| 实验 | 依据 | 结果 |
| --- | --- | --- |
| PHY 表之前先按 PCS SW_RESET | Ubuntu 移植仓库的 qmp-ufs-assert-pcs-reset-before-calibration-gts9u.patch（明确针对 SM-X910：Kalama 下游序列先复位 PCS 再写表） | PHY 仍 ok=1，控制器仍 db=1 |
| 在 ConSplitter 之前装键盘驱动 / 移除 SimpleTextInOutSerial | 修掉 SetupKeyboard: Failed to Locate STI Device Path! 与启动卡顿 | 菜单与音量键恢复，启动正常；该 DEBUG 行仍在（无害） |

加上之前的一轮：**HCE 复位（两次）、UTMRLRSR、固件 UTRL 区域、固件时钟/UFS 驱动（TEE 挡）、
SMMU 重复条目（驱动自身会拒）** —— 主机侧能碰到的控制器状态基本都试过了，
UTP 引擎仍旧不取指。剩下的差异只可能来自 ABL 交接时固件侧留下的状态，
而那需要 TEE 权限才能复现（自编 UEFI 拿不到 SCM）。

### 9.2 结论

- 这条存储路线上，**从 PHY 到时钟到链路每一环都已被证明可用**；
- 卡点是"UTP 引擎不取指"，属于固件交接态，不是再写一个寄存器能解决的；
- 下一步只有两条：NativeRamBlock + root image（绕开存储），或等有 TEE 手段时再回来。

### 9.3 对照 vendor（LineageOS gts9uwifi 内核）之后的两版（15:07–15:09）

从 zc47796741-pixel/android_kernel_samsung_sm8550（lineage-23.2）的
drivers/scsi/ufs/ufs-qcom.c 里读到 vendor 的真实复位序列：

`c
reset_control_assert(host->core_reset);   /* GCC_UFS_PHY_BCR = 1 */
usleep_range(200, 210);
reset_control_deassert(host->core_reset); /* = 0 */
usleep_range(1000, 1100);
ufs_qcom_ice_disable(host);
`

我们之前只写过一次 0（deassert），于是先补成"assert → 200 µs → deassert → 1 ms"。
结果（15:07）：

`
UFSTRACE cap=3587031f/3587031f/3587031f/3587031f    ← CAP 活着（比 HCE 复位好）
         hcs=0000010f/00000000/…                     ← HCS 归零
uic=01 → "link not up"
`

说明 **BCR 脉冲真的把控制器复位了**，只是复位后没人使能它。于是再加
HCE=1（ufshcd_hba_start）。结果（15:09）：

`
UFSTRACE hcs=0000010f/00000008/00000008/00000008    ← 只剩 UIC_COMMAND_READY
UFSBRING hce=00000000                                ← HCE 写不进去
uic=ffffffff → "link startup timeout"
`

**结论：控制器被真正复位之后，HCE 写不进去**——它需要的是 Linux
ufs_qcom_power_up_sequence() 那一整套重新初始化：
**BCR 释放 → PHY power_on → phy_calibrate（含 assert/deassert ufs_reset）→
select_unipro_mode → ICE → 时钟 → HCE → link startup**，
而且其中 PHY 的 ufs_reset 是由 UFS 主机控制器提供的（vendor 的
ufs_qcom_host_reset 会连带复位 PHY）。

我们目前只做了"BCR 脉冲 + PHY 表 + HCE 一次写"，缺的是
**复位后把 PHY 的 reset 线也按 vendor 的顺序再走一遍**（phy.calibrate() 内部
先 assert ufs_reset、写表、再 deassert）。

至此设备已恢复到稳定镜像（2fd82a66…，能跑到 NOP OUT）。
下次的入口很明确：照着 ufs_qcom_power_up_sequence() 逐行实现"复位后重初始化"，
而不是只补单个寄存器。
