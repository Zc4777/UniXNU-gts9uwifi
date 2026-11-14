# uefi-gts9uwifi

`gts9uwifi` 的 UEFI 平台包（Mu-Silicium / Project Mu），用于
[uefi-sheng](https://github.com/UniXNU/uefi-sheng) 检出。它让固件在
Samsung Galaxy Tab S9 Ultra（Wi-Fi，SM-X910）上启动，并把
**UniXNU / UniXNUDxe / UniXNURamDiskDxe / DarwinBoot** 编进固件卷。

上游原本只有 `Platforms/Samsung/gts9wifiPkg`（Tab S9，SM-X710，11" 2560×1600）。
本包是它的兄弟机型版本：同一颗 SM8550、同一套三星 ABL，换掉板级常量并接上 UniXNU。

**状态：已在真机跑通。** 2026-11-01 于 SM-X910（LineageOS 23.2 底包、已解锁）刷入后，
ABL 接受镜像 → `SimpleFbDxe` 建立 GOP → BDS 拉起 `UniXNU.efi` → 菜单显示、音量键/电源键可导航。
细节与踩到的坑见文末「真机结果」。

## 内容

```
Platforms/Samsung/gts9uwifiPkg/
├── gts9uwifi.dsc                    平台描述：PCD、SMBIOS、framebuffer 2960×1848、UniXNU 模块
├── gts9uwifi.fdf                    FD/FV 布局、region 布局、UniXNU 四个模块
├── gts9uwifi.dec                    包声明
├── DeviceBuild.py                   stuart 入口（直连 Mu-Silicium 的 build_uefi.py 时用）
├── Include/APRIORI.inc              DXE 派发顺序（厂商 DXE 受 GTS9UWIFI_VENDOR_HW 控制）
├── Include/DXE.inc                  DXE 驱动清单（同上），含 SPMI 按键驱动
├── Include/RAW.inc                  SecParti.cfg / uefipil.cfg / QcomChargerCfg.cfg
├── Drivers/ShengKeyInputDxe/        从 sheng 收编的 SPMI 按键驱动（电源/音量）
└── Library/
    ├── MemoryMapLib/                物理内存映射（DDR carveout / MMIO）
    └── ConfigurationMapLib/         Qcom 配置键
Resources/Configs/gts9uwifi.toml     boot.img 参数（header、FD 0xA7100000/0x300000）
Binaries/gts9uwifi/README.md         vendor 二进制占位与导入说明
```

## 并入 uefi-sheng

```sh
cp -r uefi-gts9uwifi/Platforms  uefi-sheng/
cp -r uefi-gts9uwifi/Resources  uefi-sheng/     # 只合并 Resources/Configs/gts9uwifi.toml
cp -r uefi-gts9uwifi/Binaries   uefi-sheng/
```

合并后应当只有三处新增：

```
uefi-sheng/Platforms/Samsung/gts9uwifiPkg/**
uefi-sheng/Resources/Configs/gts9uwifi.toml
uefi-sheng/Binaries/gts9uwifi/README.md
```

## 构建

通过 UniXNU（推荐，会一起处理 FD 尺寸与 preflight）：

```sh
cd UniXNU
./unixnu build firmware -D ../UniXNU-gts9uwifi --uefi ../uefi-sheng
```

或者直接走 Mu-Silicium 的驱动脚本（不经过 UniXNU）：

```sh
cd uefi-sheng
python3 build_uefi.py --device gts9uwifi --release DEBUG
```

`unixnu` 用 EDK2 的 `build -p <dsc> -D FD_BASE=... -D FD_SIZE=...` 直接调用，
**不走** `DeviceBuild.py`；`DeviceBuild.py` 是留给 Mu 自己的 `build_uefi.py` / stuart 的。

产物：`Build/gts9uwifiPkg/DEBUG_CLANGPDB/FV/SILICIUM_UEFI.fd`，必须**恰好 0x300000 字节**
（`NumBlocks` 在 FDF 里写成 `0x300` 而不是 `$(FD_BLOCKS)`：unixnu 传的是十进制 768，
EDK II 的 FDF 解析器按十六进制读，会变成 0x768）。

## 哪些是板级的，哪些是复用的

| 已按 Ultra 改 | 直接复用（同 SoC） |
| --- | --- |
| framebuffer 2960×1848×32 | `Silicon/Qualcomm/KailuaPkg`（SM8550：GIC、8 核、ACPI） |
| SMBIOS（Samsung / Galaxy Tab S9 Ultra (Wi-Fi) / gts9uwifi） | `Silicon/Qualcomm/QcomPkg` |
| PLATFORM_GUID / FvNameGuid / FILE_GUID | `Silicon/Silicium`（SEC、SimpleFbDxe、SmBiosTableDxe…） |
| `SOC_TYPE = 1`（SM8550-AC） | `Silicium-ACPI` |
| vendor 目录（字面量 `Binaries/gts9wifi`） | `BootShim`、`Resources/Scripts/mkbootimg.py` |
| UniXNU 四个模块 + `UniXNULib`/`FdtLib` | 内存映射（与 gts9wifi 相同，见下） |
| SPMI 按键驱动（收编自 sheng） | — |

`MemoryMapLib` 与 `ConfigurationMapLib` 目前**逐字沿用 gts9wifi**：这些地址来自三星 ABL
的固定 carveout，同代平板一致。文件头注释里列了拿到 SM-X910 固件内存图后要复核的
四段（Display Reserved / TZApps / DXE Heap / 缺失的 GCC 与 UFS 区间）。

## vendor 二进制

`Binaries/gts9wifi` 是上游 Device-Binaries 子模块里已有的目录；`Binaries/gts9uwifi`
在本包里只有一个 README。`Include/*.inc` 里所有厂商 INF 都写成字面量
`Binaries/gts9wifi/...`，并包在 `!if $(GTS9UWIFI_VENDOR_HW) == 1` 里。

`GTS9UWIFI_VENDOR_HW = 0`（默认）时固件只跑 Mu 自己的驱动：显示由 `SimpleFbDxe`
复用 ABL 留下的 splash 缓冲，按键由 `ShengKeyInputDxe` 读 SPMI，存储完全不碰。
把 `GTS9UWIFI_VENDOR_HW` 打开（UFS/时钟/充电/面板走原厂 DXE）之前，必须先导入
SM-X910 自己的 `SecParti.cfg`、`uefipil.cfg`、`QcomChargerCfg.cfg` 和面板 XML，
并把 `Binaries/gts9wifi` 换成 `Binaries/gts9uwifi`。

## 如果 ABL 拒收镜像

按顺序检查（2026-11-01 的真机结果就是前两条）：

1. **追加 DTB 的板级身份**：`model` / `compatible` / `qcom,msm-id` / `qcom,board-id`
   必须是这台机器的值。ABL 拿它们和设备匹配，不匹配就进 Download mode。
   `scripts/fetch-gts9uwifi-dtb.py` 会从 `vendor_boot` 里取基树并改写这四个属性。
2. **镜像要铺满 boot 分区**：boot 是 `100663296` 字节（96 MiB），原厂镜像末尾有 AVB footer。
   只写 2 MiB 会把旧内核尾巴和旧 footer 留在后面，ABL 同样拒绝。用 `truncate -s 100663296`。
3. **header 版本**：原厂是 v4，`unixnu bootimg` 只会出 v0。可用的拼装方式见
   `tools/wsl-bootv4.sh`（`mkbootimg.py --header_version 4 --dtb …`）。
4. **确认 vbmeta 已关**：AVB flags 3，否则 ABL 校验签名后直接回 Download mode。
5. **确认 FD 尺寸**：不是 0x300000，BootShim 的 `_Payload` 偏移校验会失败（`unixnu bootimg`
   会报 "a literal pool or padding separates the _Payload label"）。

## 验证清单（P1）

- [x] `unixnu build firmware` 成功，FD = 0x300000 字节
- [x] `python3 scripts/check-gts9uwifi.py`（UNIXNU_UEFI 指向检出）输出 `ok`
- [x] 构建日志里出现 `UniXNUPkg/Application/UniXNU/UniXNU.inf` 等四个模块
- [x] `FVMAIN.Fv` 里有 `ShengKeyInputDxe` 与 `SimpleFbDxe`（`grep -c` 命中）
- [x] 真机：ABL 接受镜像，`SimpleFbDxe` 建 GOP，BDS 拉起 `UniXNU.efi`，菜单可见、
      音量键/电源键可导航

## 真机结果（2026-11-01，SM-X910，LineageOS 23.2 底包，已解锁）

按时间顺序踩到的五个坑，全部已修正并记录在代码注释里：

| # | 现象 | 原因 | 修正 |
| --- | --- | --- | --- |
| 1 | 刷完直接回 Download mode | 追加的 DTB 还是 `vendor_boot` 里的 SoC 树（`compatible = qcom,kalama`，`board-id <0 0>`），ABL 校验不过 | `fetch-gts9uwifi-dtb.py` 提取后把 root 身份改成这台机器的：`model`、`compatible qcom,kalama-mtp,…`、`qcom,msm-id <0x218 0x20000 0x207 0x20000 0x207 0x10000 0x218 0x10000>`、`qcom,board-id <0x10008 0x3>`（值取自平板自己的 dtbo overlay） |
| 2 | 刷完还是回 Download mode | 只写了 2 MiB，boot 分区 96 MiB 后面全是旧内核残留 + 旧 AVB footer | 用 `truncate` 把镜像铺满 100663296 字节再打包 |
| 3 | 卡在 `Loading driver … EnvDxe.efi` | `Include/*.inc` 里 `Binaries/…` 的厂商 DXE 是无条件编入的（上游 gts9wifi 如此），它们在 `GTS9UWIFI_VENDOR_HW = 0` 时会挂 | 把 `APRIORI.inc`/`DXE.inc` 里所有厂商 INF 包进 `!if $(GTS9UWIFI_VENDOR_HW) == 1` |
| 4 | `ASSERT [RamManagerDxe] … Failed to Locate RAW Partition Protocol!` | `RamManagerDxe` 要枚举分区，没有存储驱动就断言 | 同样包进 `!if $(GTS9UWIFI_VENDOR_HW) == 1`；内存扩展交给 UniXNU 的 `ShengBootMemoryDxe` |
| 5 | 菜单出来了，但 `[Bds] Connect ConIn failed`，按键无效 | 固件里没有任何输入设备 | 把 sheng 的 SPMI 按键驱动原样收进 `Drivers/ShengKeyInputDxe`（PON 电源/音量下 + PM8550 GPIO6 音量上，本机 dts 正是 `pm8550_gpios 6`），DSC + `DXE.inc` 各加一行 |

**boot.img 最终形态**（`tools/wsl-bootv4.sh` + `tools/wsl-pad.sh` 产出）：

```
header v4, 1584 字节头, kernel = gzip(BootShim + FD) + 追加 DTB, ramdisk = 0
base 0x0, kernel_offset 0x8000, ramdisk_offset 0x02000000, tags_offset 0x01e00000, pagesize 4096
整镜像 truncate 到 100663296 字节（= boot 分区大小），tar 里成员名必须是 boot.img
```

`unixnu bootimg` 走不通这条路：它生成 header v0 且不传 `--dtb`，而 `mkbootimg.py`
对 `header_version > 1` 要求 `--dtb` 段（v2/v4 都一样）。所以镜像是用
`Resources/Scripts/mkbootimg.py` 直接拼的，`unixnu` 只负责出 FD 和 v0 中间产物。

## 还没做的

- [ ] payload：`kernel.macho` + `ADT` + `unixnu.toml` 的 FAT 卷，boot 菜单才会出现启动项
- [ ] boot 分区只有 96 MiB，而 sheng 的 kernel 约 92 MB、payload 约 184 MB；
      放不下时 payload 必须改走 UFS（需要先打通存储）
- [ ] 触摸（Goodix GT9916）、原生显示、UFS、电源：都还没有
