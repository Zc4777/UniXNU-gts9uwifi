# UniXNU-gts9uwifi

Samsung Galaxy Tab S9 Ultra（Wi-Fi，SM-X910）的 UniXNU 设备仓库。
SoC 共享来自 [UniXNU-sm8550-common](https://github.com/UniXNU/UniXNU-sm8550-common)，
固件平台包在 `uefi-sheng` 的 `Platforms/Samsung/gts9uwifiPkg`（见移植工作区的
`uefi-gts9uwifi/`）。

> **状态：基础工程已就位，还没有任何硬件结果。** 固件包、设备树、ADT 生成器、
> 预检脚本都在；内核侧的触摸、UFS、电源驱动仍是从 sheng 继承的，**不能用在这台机器上**。

## 这台机器和 sheng 的差别（决定移植工作量）

| 子系统 | Xiaomi Pad 6S Pro (sheng) | 本机 (SM-X910) |
| --- | --- | --- |
| 面板 | 3048×2032 LCD，I²C 背光 | 2960×1848 AMOLED（ANA38407），亮度走 DDIC 的 DCS 命令 |
| 触摸 | Novatek NT36532（SPI） | **Goodix GT9916**（I²C4 @0x5d） |
| 充电/电量计 | 高通 PMIC + ADSP | **SM5714** |
| 音频功放 | CS35L43 | CS35L45 ×4 |
| 引导 | fastboot | **没有 fastboot**，Odin/Heimdall + boot.img header v2 |
| 分区 | LUN 0，userdata 起于 0x2f3840 | 6 个 LUN，`userdata` = sda34 |

所以 `drivers/`、`package/`、`configs/` 里的东西可以当**骨架**，但不能当**实现**。

## 目录

| 路径 | 内容 |
| --- | --- |
| `board.toml` | 板级配置（schema 1）：IPSW、payload、firmware、bootimg、userdata |
| `configs/gts9uwifi_defconfig` | 内核 `CONFIG_XNU_*` 开关 |
| `dts/gts9uwifi.dts` | XNU 侧硬件设备树（memory 窗口、splash 保留区、CPU 簇、UFS/GPU 使能） |
| `scripts/make-gts9uwifi-adt.py` | 生成 Apple 格式的 ADT（`kernel.macho.adt`） |
| `scripts/fetch-gts9uwifi-dtb.py` | 从平板导出的 `dtbo.img` 里取**固件** DTB（ABL 要校验） |
| `scripts/check-gts9uwifi.py` | 固件步骤预检（DSC/FDF/配置/UniXNU 模块/framebuffer/vendor 二进制） |
| `drivers/`、`package/` | 板级驱动与诊断工具，**目前是 sheng 的实现** |
| `proprietary-files.txt` | 需要从固件里取的厂商文件（触摸固件等） |

## 构建

在 Linux 或 macOS 上（Windows 不支持）：

```sh
cd UniXNU
./unixnu defconfig gts9uwifi_defconfig -D ../UniXNU-gts9uwifi
./unixnu fetch       -D ../UniXNU-gts9uwifi
./unixnu status      -D ../UniXNU-gts9uwifi

# 固件 DTB 必须先准备好（从平板的 dtbo 导出）
python3 ../UniXNU-gts9uwifi/scripts/fetch-gts9uwifi-dtb.py --dtbo ~/dump/dtbo.img

./unixnu build firmware -D ../UniXNU-gts9uwifi --uefi ../uefi-sheng
./unixnu build payload  -D ../UniXNU-gts9uwifi --unique-chip-id <8 位 hex> \
    --trust-cache <bundle> --data-ramdisk <seed>
./unixnu bootimg        -D ../UniXNU-gts9uwifi --uefi ../uefi-sheng \
    --dtb build/gts9uwifi/gts9uwifi.dtb
```

刷写见移植工作区的 `docs/03-设备准备与刷机.md`（Odin/Heimdall，`boot` 分区 109,576,192 B）。

## 设备支持

| 功能 | 状态 | 说明 |
| --- | --- | --- |
| UEFI 固件（FB + 万兆菜单） | 🟡 待编译验证 | `gts9uwifiPkg` 已写好，未在真机跑过 |
| UniXNU 引导 | ⬜ 未开始 | 需要 boot.img 先被 ABL 接受 |
| 触摸 | ❌ 不可用 | 仓库里是 Novatek 驱动，本机是 Goodix GT9916 |
| 显示 | 🟡 | UEFI 侧走 SimpleFb；XNU 侧面板驱动未写 |
| UFS / root | ⚠️ | 控制器可复用，LUN/分区策略未改 |
| 音频 | ❌ | 功放型号不同 |
| 电源/电池 | ❌ | 充电器 SM5714，sheng 的 PMGR 不适用 |
| GPU | ⚠️ | Adreno 740 相同，电源投票未对 |

图例：✅ 可用 / 🟡 部分或未验证 / ❌ 不可用 / ⬜ 未开始。

## 已知问题（按优先级）

1. **触摸驱动完全是错的**：`drivers/NativeNovatekTouch` 与 `proprietary-files.txt` 里的
   Novatek 固件都要换成 Goodix GT9916（I²C4 @0x5d，IRQ tlmm25，reset tlmm24，
   三星 16 字节事件格式）。
2. **`[userdata] first_lba / last_lba` 未经核对**：写错会覆盖别的分区，
   先用 `tools/device/dump-gts9uwifi.sh` 导出 GPT 再填。
3. **仍是 schema 1**：UniXNU 已发 schema 2 迁移通告（`board.toml` + `feeds.toml` + `porting.toml`）。
4. **固件 vendor 二进制来自 gts9wifi**：`GTS9UWIFI_VENDOR_HW` 必须保持 0，
   直到导入 SM-X910 自己的 `SecParti.cfg` / 面板 XML。
5. `configs/gts9uwifi_defconfig` 与 `package/` 里的 `sheng-*` 命名沿用 sheng 的驱动，
   换驱动时一起改。

## 参考

- 移植工作区（可行性、路线图、刷机、构建环境、硬件档案）：本仓库上一级目录的 `docs/`
- UniXNU 文档：https://unixnu.com
- 设备页：https://unixnu.com/devices/gts9uwifi
- 三星出厂设备树（`gts9uwifi_eur_open_*.dts`）：https://github.com/samsung-gts9u/android_kernel_samsung_sm8550-devicetrees

## License

BSD-2-Clause-Patent. See [LICENSE](LICENSE).


## 2026-11-10 memory v42

v41 hardware received342MiB, not12GiB. v42 firmware adds bounded read-only Qualcomm SMEM item402 RAM discovery and explicit MMU mapping before GCD publication. The eight-core/two-cluster kernel, signed OS/SystemOS policies, trustcache and persistent Data are unchanged. Actual high-memory boot/DMA remains unverified until next serial capture; requested12GiB is a ceiling, never proof of usable RAM. Full report: F:/Tab S9 Ultra WIFI/docs/30-v42实际RAM表与高地址发布.md.


## 2026-11-10 v43 hardware correction

Runtime v42 diagnostics report SMEM12/RAM3 rc7, FDT8 banks with highest PA44GiB, while owned RAM is342MiB. v43 separates the64GiB PA bound from16GiB bank capacity and12GiB allocation ceilings. Adds bounded UFS success logs, original process exit reason diagnostics and missing secondary opt-in/initialization boot arguments. Both memory/SMP success and desktop crash causes await hardware logs. CPU0 fallback and Data preservation qualified in final packages. See F:/Tab S9 Ultra WIFI/docs/31-v43桌面崩溃与实际高地址.md.


## 2026-11-10 v44 bootstrap pool

v43 CPU0/high-memory photo reports9GiB-2MiB atPA0x80007c000 and no USB. Native4KiB startup reserves16 temporary-table pages; this window requires21 and must enter the pre-MMU exhaustion loop. v44 reserves32 pages (12GiB worst28), retains the guard and fixes the later pages-vs-bytes check. Final binary clear/guard immediates verified. Onlykernel changed; CPU0-first hardware test pending. See F:/Tab S9 Ultra WIFI/docs/32-v44早期页表容量.md.


## Local gts9uwifi startup experiment (2026-11-10)

v44 hardware initialized9GiB and reportedCPU1 online, then stopped during concurrent secondary startup. This worktree preconfigures shared SPI-IPI distributor fields on BSP, publishes all registered secondary nubs through an atomic ready mask, and runs one BSP-bound sequential starter with bounded post-return waits and per-core SMP45 diagnostics. The actual gate passes ASan/UBSan concurrent-producer tests; kernel/prelink and package checks pass. v45 hardware success and the precise cause of the v44 hang remain unverified. Existing PSCI, GIC and XNU ABI are retained. Official16040839 was compared read-only; its renamed smp arguments are not silently substituted for this pinned revision's sheng-smp arguments.


## Local v46 startup readiness experiment

v45 hardware reached initCPU step7/PSCI0 on CPU1 and2 and stopped after startingCPU3. v46 additionally gates next-core startup on both per-core IPI and timer ISR receipt, with one empty IPI probe and bounded post-return waits. Adds kernel preparation/cache/driver stages and PSCI call-return markers; keeps control and return semantics. Predicate failure cases and kernel/package checks pass; the actual stall cause and hardware cure remain unproven. Separate3E isolation fallback does not replace the8-core goal.


## Local v47: standard SystemOS library paths

Retain the hardware-booted three E cores while investigating desktop startup. Enable the existing authenticated read-only native SystemOS root union and disable the legacy VM cache carrier exception. Preserve actual-device/UUID, read-only, APFS, root mount graph, original OS recheck and dual-volume manifest gates. Add OWNERFILE47 lookups for two libraries implicated by v46 service aborts and launchd. Original sealed SystemOS contains both libraries, independently read with a read-only APFS reader; original image/trust/cache/Data bytes remain unchanged. The extracted production mount function passes host control-flow checks with mocked API boundaries and the canonical kernel/package checks pass. Hardware validation and desktop success remain pending.


## Local gts9uwifi v48 GOP experiment

The SM-X910 iPadOS17/21H461 candidate selects GopFramebuffer19ef3a7 and binds the original Legacy family after validating its unchanged executable hash, constructor ancestry and358-entry dispatch. Device recipes reuse the existing static ABI checks with actual candidate inputs; no QEMU observation is invented. The real PE console resource backs the owned platform nub and CPU scanout path. Foreign-board power/input probes and client-vtable observers are omitted. GPU/fence capability is unavailable; BootProgress must remain disabled in this minimal integration. Host request-state sanitizer, component/object/ABI checks and canonical kernel/prelink pass; actual display registration, rendering and desktop remain hardware-pending. Device documentation: docs/36-v48原始显示族与GOP后端.md in the task output project.


Local gts9uwifi v50: runtime mode samples proved preferredScale0 despite the late unit-scale policy. Publish the explicit logical display-scale1/rotation0 in the initial chosen ADT before original display modules load. Exact v49 kernel retained; only these two own boot properties change. Hardware validation of the mode and desktop remains pending.


Local gts9uwifi v51: v50 still observed preferredScale0. Unchanged MobileGestalt reads chosen/display-scale as a four-byte integer; the encoding was correct. Add real chosen-value checkpoints and an explicit, once-per-path cache backup experiment on the already-qualified writable Data mount. Only two fixed MG cache paths, NOFOLLOW/regular-file/same-mount gates and RENAME_EXCL with preserved backup suffix; never alter preferences, keybags, original answers or validation. Production helper success/12 refusal checks and canonical kernel/package verification pass. Use the canonical device kit source, not a manually staged temporary package copy. Actual cache presence and desktop outcome remain hardware-pending.


Local gts9uwifi v52: release the early acquired text console through PE_initialize_console(kPEReleaseScreen) only during preparation of a real, validated GOP copy. Preserve USB logging; do not release without valid mapping/dimensions or in interrupt context. Bounded actual client/validation/copy/completion events and four work-loop samples distinguish frames from mere display registration. Production-helper state/refusal tests and canonical kernel/package checks pass; actual scanout and desktop remain hardware-pending. v51 hardware confirmed chosen1 and successful preserved-cache backup, with no prior FBS mode abort in the recorded window; independent liveactivitiesd abort remains.


Local gts9uwifi v53: owner photos show the real upgrade UI, then a top-to-bottom black wipe; no touch input. v52 reached accepted first swap but no completion marker. Default back to no explicit console release while tracing preparation, mapping, flush, scan and copy in the owned generated translation unit. Retain original dispatch, real buffers and refusal semantics; no GPU or touch capability is advertised. Production policy tests and canonical build/package checks pass. Hardware effect remains pending. The same-model Ubuntu port supplies Goodix Samsung16-byte/GPI-I2C and device GPU firmware/OPP references; these need XNU integration.


Local gts9uwifi v54: v53 hardware completed three real frame copies, followed by two requested blank frames and powerstate0. Add a board-owned Goodix GPIO-I2C source on proven SDA44/SCL45/IRQ25, checked firmware/IC_INFO, Samsung PID6936 16-byte override and real original IOHIDDevice reports. No firmware flashing, power/reset writes, fabricated input, vtable interposition or GPU claim. Restore pins after refusal/error. Protocol and production-pin ASan/UBSan tests plus exact original 207-slot HID ABI checks pass; runtime input, power/reset handoff and desktop remain pending.


Local gts9uwifi v55 hardware finding: v54 stopped stage2/-12 with SDA/SCL/IRQ ctl1 and low inputs; pull-down had been preserved. Explicit SDA/SCL 2.2k pull-up (bit13|3) is now retained across open-drain transitions, IRQ is a weak-pull-up input. After a real frame, request only board-DT L12B 1.8V/L14B 3.2V using the already hardware-verified local RPMh ACTIVE mechanism and guarded fresh commands; hold reset24 low before requests, wait15ms, release high and wait100ms. Shared rails are never disabled. Protocol, production pins and power guards pass ASan/UBSan; original HID ABI and canonical build pass. Runtime touch remains pending. No original UFS source or signed-system/authentication change.


Local gts9uwifi v56: v55 hardware verified PID6936, IC_INFO and hundreds of actual successful HID reports, while the user still sees black/log output. Pause the existing video console with PE kPEDisableScreen before valid CPU scanout; never use the previous release/progress-init path. Record actual console_is_serial and use direct kprintf diagnostics. Classify only the owned HID interface/event-service subtree. Print existing first-eight-frame nonblack/palette stats (no added scan), bounded registry/coordinates and separated bad-frame reasons. Policy/input/power/pin ASan/UBSan and canonical ABI/build checks pass; actual display, UIKit input and desktop remain hardware pending. GPU remains unavailable.


Local gts9uwifi v57: v56 hardware verified real white source frames and successful CPU presentation, followed by requested blank frames; the user still reports no touch response. 298/782 touch reads were rejected (header/point checksums), with samples consistent with a changing header during GPIO reads. Use 2us wait phases and <=3 checksum-plus-stable-header read-only snapshots before the existing single acknowledgement. Preserve all rejection checks. Re-announce only the classified owned HID event service using property-change and asynchronous registration; observe actual service open state/IDs, without claiming UIKit consumption. Production snapshot/power/pin/protocol ASan/UBSan plus exact HID ABI/canonical build pass. Hardware interaction remains pending; GPU and legitimate blank semantics are unchanged.


Local gts9uwifi v58: v57 hardware reached447 real events/bad0, but device/interface remained closed while AppleUserHIDEventService had an event user client. The selected public source distinguishes its DriverKit startup from the kernel IOHIDEventDriver report-opening callback path. Before creating the owned touch interface, add one catalogue personality for the unchanged kernel parser, constrained by the exact owned product, I2C and touch usage. Require the actual kernel parser and device-open before sending. No Apple code, DriverKit global policy or client permission change. Actual XML scope, canonical build/ABI/package checks pass; interaction/desktop remain hardware pending. Existing production input tests are inherited by exact source hashes.


Local gts9uwifi v59: v58 hardware opened device/interface/kernel parser and stopped blanking per user, but upgrade swipe still has no visible response. The reviewed reference notes missing edge-origin semantics in generic digitizer reports. Add a normal owned IOHIDEventDriver subclass, not foreign-vtable interposition: mark only real edge-start contacts through their real lift and forward the original event/options once. Exact original220-slot/264-byte parent, actual event API slots and complete public child getter are audited; only own0/1/7/198 override. Production policy/dispatch ASan/UBSan and canonical build pass. Use the actual kernel owner for the scoped personality. Runtime event fields/edge flags and UIKit response remain pending; GPU/authentication and display behavior are unchanged.


Local gts9uwifi v60: explicit user authorization for the official unprotected/no-passcode development fixture. Board callbacks report sls3; no keys, protected keychain or passcode/file data protection are supplied. Official implementation remains unchanged; metadata registration is deferred and an existing AppleKeyStore is refused. Actual late objects are linked. Source-matched ASan/UBSan boundary and final build/package checks pass. Data, signed systems, original instructions, authentication and UFS are retained. Passcode-page progress and screen wake remain hardware pending.
