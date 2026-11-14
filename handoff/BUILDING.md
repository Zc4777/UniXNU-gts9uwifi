# 构建输入和源码恢复

本交接保存的是最后工作状态，未再编译或做构建后测试。不要把历史脚本直接运行成功视为已验证承诺。

## 工作区

原 Linux/WSL 根目录为 `/home/zc4777/unixnu-work`，其中 `UniXNU` 和 `UniXNU-gts9uwifi` 并列。Windows 侧历史脚本所在目录的 `work/` 与 `outputs/` 被多处直接引用。`history/work/` 保存了该批脚本；`earlier-workspace/` 保留更早的 UEFI 平台文件与文档。

UniXNU 核心基线为 `5e839fb26be0332a521e870b6bf0bcdf82520409`。先获取该版本及它声明的模块，再将 `core-overlay/` 中的同路径文件覆盖到核心工作目录。`sources.json` 中的 `core.deleted_files` 如非空，还记录了原工作区删除的文件。板级工程本仓库的根目录即最后板级工作文件。

## 本地模块

v205 内核调用使用以下 `--local-module`，路径应改为本地恢复后的实际路径：

| 类型与名称 | 本交接中的源码 |
| --- | --- |
| `driver:ShengUfs` | `modules/ShengUfs` |
| `driver:QcomXnuUsbDebug` | `modules/QcomXnuUsbDebug-gts175` |
| `refer:Adreno740` | `modules/upstream200/Adreno740` |
| `driver:Ath12kWifi` | `modules/Ath12kWifi` |
| `driver:ArmCpu` | `modules/upstream200/ArmCpu` |
| `driver:ArmDTPlatform` | `modules/upstream200/ArmDTPlatform` |
| `driver:GopFramebuffer` | `modules/upstream200/GopFramebuffer` |
| `kit:ArmSmmu4K` | `modules/upstream200/ArmSmmu4K` |
| `kit:AdrenoFirmware` | `modules/upstream200/AdrenoFirmware` |
| `kit:AdrenoPM4` | `modules/upstream200/AdrenoPM4` |
| `soc:sm8550` | `modules/upstream200/sm8550` |

`modules/core-local/` 另存核心原目录中已有的本地改动，避免只复制板级仓库而丢失 UFS/CPU/显示/启动链的旧适配。已有 `feeds.toml`/`unixnu.lock` 不能单独代表 v205 使用的全部来源；真正的 overrides 见 `build-records/work/gpu205/kernel/build-success.json` 和 `history/work/build205.py`。

内核入口仍为 `./unixnu build kernel -D <board> --local-module ... --kernelcache <原始21H461内核> -j8`，环境设置 `XNU_QCOM_USB_DEBUG=1`。这里只记录原调用，不重新执行。

## Metal / Turnip

v205 使用 AdrenoMetal `73d582fd4d5772b1f5fa83581a25077a16f2b6cd`、配套 Rust bridge 和 Turnip。`toolchains/gts-metal194/` 与 `toolchains/gts-turnip199/` 保存相应构建脚本/补丁，`modules/upstream200/AdrenoMetal` 保存匹配源码。编译器来源、版本及其他具体输入见 `build-records/work/gpu194/upstream.json`。

历史 `userspace205.py` 复用了 v194 的 `NativeBridgeMetalFrontend.o`/Rust bridge 和 v199 Turnip 成品；这些二进制未随源码发布，需要用对应工具链重新生成。v205 只重编插件并嵌入 QuartzCore 的 primelist。不能拿新版上游任意替换这些配套依赖。

## 必须自行准备的输入

- iPadOS 17.7.11 / 21H461 的原始内核及系统/cryptex/信任输入；Apple SDK、工具链与原工作流要求的授权系统组件。
- SM-X910 匹配的原始 boot/设备树/UEFI 固件模板、生成 GPU 固件头文件所需的原始 Samsung/Qualcomm 固件。
- Wi-Fi 压缩固件和其他未放入源码仓库的厂商二进制。文件来源说明、Notice、散列及生成脚本保留在仓库；`private-inputs.json` 列出被主动留在本地的已识别固件输入。
- 历史打包脚本引用的前版 payload、metadata、补充库和构建中间产物。恢复这些输入、改为自包含流水线仍需接手者处理。

`pack205.py` 当时生成 AP 内仅含 `boot.img` 的包，不包含 BL/CP/CSC/userdata。FAT 84 MiB，boot 96 MiB，内核偏移 25,869,312 字节，内核 54,456,320 字节。布局、签名、addon 长度、散列和偏移相互依赖，不能仅替换内核或单个库而假定其他元数据仍有效。

最终历史包的标识见 README；该包不在 GitHub 发布，也没有被标为可恢复设备的固件。
