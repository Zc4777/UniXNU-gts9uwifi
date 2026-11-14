# 当前工程交接

用户在 2026-11-13 明确要求，构建打包完成立即交付 AP，随后看真机串口。使用构建器和打包器内置检查，交付前无需再单独跑二次校验或重复离线回归。

v177 真机：GMU decode=0 verified=1，预检 15 块通过，渲染检查成功，IOAcceleratorES=1，backboardd 桌面 frames 持续增长且 failures=0。Wi-Fi 端点 17cb:1107，BAR60400000/2MiB，BHI版本2/1，EE0(PBL)，apps SMMU SID1401未匹配，free slot7/bank1，gfsr0。

v178：新增私有 native4K DMA、真实缓存属性查询、全局/上下文 fault IRQ、官方完整固件、Ath12kWifi MHI/QMI 和一次诊断扫描；系统网络接口仍未接通。GPU、USB、充电源码保持 v177。成功 AP 位于 work/wifi178/firmware-layout92-ready，已发布 outputs/boot-wifi-mhi-v178.tar；SHA256 8748d00e987587f1fa64277349a80928be437c4ff454322107e4cb700a9a3746。firmware-final、firmware-layout92、firmware-layout92-final 均为失败打包，禁止使用。内部 FAT92MiB，前置间隙24MiB，boot96MiB。必须以刷后的 GTSWIFI178 日志判定实际进展。

串口采集器真实主机 PID7868，COM4，目录在前一日 work/serial-gpu-live158。受限 Windows 视图可能漏掉真实进程；用需要主机权限的只读命令或 WSL 读取实际状态，避免误判进程退出。无需拔插、无需另起采集器抢占 COM4。

v179 真机恢复 XNU 入口和 COM4（连接 23，起始偏移 4922063），GMU 校验和 IOAcceleratorES 发布成功。采集停在 5021993 字节。最后 Wi-Fi 记录是 power-result=0，随后没有端点、DMA 或 MHI 日志，也没有 panic 记录。v180 把探测默认延至 75 秒，增加各阶段日志，并在确认 PHY pipe 时钟与 iATU/链路就绪后才访问下游寄存器。用刷后的 GTSWIFI180 日志确定停点。

v180 真机串口连接 24，起始偏移 5021993，停在 5185366 字节。桌面提交持续成功至 2640，随后最后一条为 GTSWIFI180 phase=endpoint-config atu-ready=1 link-ready=1。下一条源码操作是下游 PCIe 配置空间的 Vendor/Device ID MMIO 读取。未出现端点识别、固件或 DMA 日志。v181 默认 Boot 跳过 Wi-Fi，Boot (Wi-Fi test) 才走探测。测试路径配置 Gen1、默认完成超时及链路稳定观察后访问下游，须真机确认。

v181 普通 Boot 真机串口连接 25，起始偏移 5185366。已越过 120 秒、GPU 桌面提交 10080+ 且状态 0，无 Wi-Fi 探测日志或 panic。此轮确认普通入口可用，Wi-Fi test 尚未运行。

v181 Wi-Fi test 真机串口连接 26，起始偏移 5360538，停在 5526543。Gen1 通过端点 ID、BAR、BHI（EE=0），最后一条为 GTSWIFI177 bhi-version=2/1 execution-env=0 image-status=0。没有固件或 DMA 输出。用户确认卡死。v182 将 MAC 和固件解压校验移到 PCIe 上电前，跳过交接时重复的 endpoint ID / command 读取，记录 capability 每次读取前的偏移，且提前失败不访问下游进行清理。

v182 Wi-Fi test 真机串口连接 27，起始偏移 5526543，停在 5692712。有 gts-wifi=1 和 scheduled delay-seconds=75，60 秒心跳正常，最后一条桌面 submit=4080 status=0。没有 GTSWIFI182 首条 prepare-mac 标记，也没有本轮 PCIe 上电或 panic。不能把 v181 的 BHI 后卡点直接套到 v182。

同款 SM-X910 postmarketOS 移植记录在 v0.20/v0.22 遇到 PCIe0/WCN 探测期间无 panic 的间歇停机，v0.23 隔离无线后桌面启动成功。v0.45 修正 PIPE mux 后 Gen2 x2 枚举成功，v0.49 官方 amss 配 QRD ELF BDF 实测联网。Ubuntu 的 MHI 冻结记录属于睡眠恢复。来源 https://github.com/agcarbajo/postmarketos-galaxy-tab-s9-ultra/blob/master/docs/development-notes.md 和 https://github.com/agcarbajo/ubuntu-galaxy-tab-s9-ultra/blob/main/docs/hardware-status.md 。

v183 PCIe only 真机连接29，从5812738开始。Gen1枚举、BAR、BHI寄存器全部通过，pcie-only-done后桌面继续提交。固件单测连接28停在worker唤醒之前，不能认定固件解压导致。v184改用XNU lz4raw_decode_buffer解压，4份官方固件真机SHA校验全过，停在DMA准备-8。

v185将128MiB缓冲区改为PAGE_SIZE对齐的wired分散页，通过kvtophys逐4KiB确认物理页和VM_WIMG_WCOMB，以ArmSmmu4KBuild映射连续IOVA10000000。小页表池仍要求连续并逐页验证。真机32768页、66张表、SID1401/slot7/bank1/ASID256映射成功，MSI成功，驱动返回-16。v186取消固定75秒，等待GPU与音频开机初始化结束的gts_audio_bootstrap_finished186，增加驱动阶段日志，真机定位cfg80211失败。

v187修复板级未注册org.unixnu.wifi.control控制套接字，代码复用work/wifi176/refs/sheng/package/WifiProbe.cpp的ControlClient/controlStart，经XNU17头文件适配。nw_wifi_set_platform在暴露套接字回调前调用。真机连接33从6611545开始，control-endpoint=0，BHI/BHIe上传amss成功，MISSION MODE、QMI固件版本和101个信道正常，stage4/error0，无DMA故障。但nw_wifi_scan原接口只排队给用户态supplicant，当前未安装daemon，12秒后回调bss0且stats.scans=0，不能报告真正完成无线扫描。v188新增worker-only nw_wifi_scan_kernel，复用cfg80211的scan函数和BSS事件，拒绝已有用户态owner，普通nw_wifi_scan保留原行为。板级首次扫描调用新接口。原生设置选网、en0与supplicant接入仍待完成。

GPU范围已核实，package/GtsDesktopPlugin144.mm仅允许backboardd、Preferences、iconservicesagent。用户报告高热、低帧率和不稳定。当前观察到电池3.699V/-1.23A（电池贡献约4.6W），USB输入仍500mA，最近64次submit-to-transfer平均6.4ms/max15.4ms，面板120Hz；不能用这些数据推出全应用120FPS或热源归因。GPU调频日志在348/680MHz间切换。

v188真机连接34从6790767开始，真正的cfg80211扫描完成1次，BSS22，其中2.4GHz/5GHz各11。v189加入上游WifiNet.cpp（GtsWifiNet189.cpp，去掉依赖缺失的调度诊断）及原生en0、Apple80211 ioctl、iOS17/arm64 supplicant。交叉编译使用iPhoneOS16.5 SDK和ld64.lld，ldid签名，原启动缓存增加supplicant，信任缓存owner模块追加对应hash，ADT增加arm-io/wlan。metadata189把addon从14个文件增加到16个。

v189真机连接35从6965222开始，en0及IOKit网络类发布，控制中心实际读取25个网络，设置没有WiFi面板，用户报告GPU失效。关键日志GTSEXEC122 refused files=-1 error=80 stock-cache=1。真正原因在GtsUserdataGpu169.h，fresh userdata provider对boot addon仍只接受12/14文件，拒绝新的16文件，尚未读取supplemental内容即返回-1。与补充库固定hash不一致无关，旧hash仍正确。导致整个GPU/audio/supplicant/launch-cache挂载失败。v190修复provider允许16个boot文件，并使kern_exec接受合并两个supplemental库后的18文件；WiFi正常启动时用新的unixnu-wifi190-backup后缀保留旧MG能力缓存并触发一次重建。v190复用v189用户态/metadata，等待真机验证安装、设置面板、连接和DHCP。

v190真机连接36，GTSEXEC122 files18/written4/same14/error0，GPU桌面提交恢复并持续增长。设置仍无WiFi面板，supplicant反复被AMFI Launch Constraint Violation拒绝（launch type1），没有成功关联/DHCP。排查使用原始OS镜像位于~/unixnu-work/tools/mnt-systemos-v47/root（命名误导，实际是OS），真正Cryptex位于mnt-systemos162/root。原始Preferences引用MobileGestalt_get_wifiCapability。work/analyze-wifi191.py和inspect-mg-wifi191.py复用UniXNU/scripts/audit-target-metal-discovery.py读取原始dyld缓存。实际导出函数1a0247d74查P6z8eNrRPcv0AcKPML0iow（wi-fi），回调1a0221fd0查询mtHZd1H8XJ2DMVtNVUSkag（wifi），真实回调1a021e95c需要有效的6字节WiFi MAC。取MAC函数1a0228284首先查IODeviceTree:/chosen的mac-address-wifi0，其次sdio/wlan/marconi-wifi。

v191在ADT /chosen添加mac-address-wifi0，/arm-io/wlan添加local-mac-address；按当前驱动相同的SHA256(unique-chip-id)推导，得到12:43:ef:72:ea:08，保留本地管理位。MG缓存备份后缀更新为wifi191。移除不能启动的独立launchd supplicant job，改用已实测可启动的自有gtsgpulaunch117载体，普通launch-type0子进程运行--wifi-supervisor191，再spawn原始supplicant并waitpid，异常退出后3秒重启。保持原GPU探测和原DumpPanic SETEXEC流程。重新编译/ldid签名载体、更新其owner trust hash和启动缓存签名；文件仍16个，fresh merge18。实际面板和认证结果待真机。临时只读挂载mnt-wifi191已卸载。

v191真机连接37，从7512689开始，终止于7601217，采集器随后waiting，不抢占COM4。GTSEXEC122 files18/written3/same15/error0/cache5/0。WiFi固件MISSION MODE、QMI/radio101信道及en0正常，但launchd在启动载体执行前退出：namespace7/subcode1/No service cache。缓存加载器PID22确认新cdhash ead8ec80af29588b5e4be603240563bbb7baf288可信、附加签名并发送缓存成功。init_exclavekit的not enforcing告警在成功v190也存在，不是致命点。work/inspect-cache192.py证明v191缓存内容与v188逐字节相同（887338字节/SHA256 99c81e8c15760c93ae1cb4824bfd8be5188c67d6b893a8f6572e237a3a74109b），不能称plist序列化损坏。原launchd反汇编确认No service cache分支发生在_xpc_create_from_plist未得到字典后。文件写入原代码已有O_TRUNC，尚无证据证明截断错误。

v192针对缓存交接回退：保留v191 MAC/认证载体和16文件包；恢复v188真机已启动的缓存及其原始签名组合（cdhash0e37954a5474b5190317d81c44af7b9e9e63c014，仍在现有owner trust内），将两份缓存文件和内核bind源改为/private/var/ngpu/launch-cache192，避开旧userdata上同名已签名vnode的原地覆盖。安装时逐字节读取缓存及sig并核对大小/模式，打印GTSBOOTCACHE192 exact/reused，读回不符按EIO拒绝安装。stage192.py构建中，尚未真机证实恢复启动；不能宣称根因已证明是旧文件复用。

v192构建AP已发布，SHA256 7cb19d645f1a659072e68a8ffc49e61d7968f02791fb36e356944d463ef952e6。真机连接38从7601217开始，bootcache192两文件读回exact1，成功进系统，用户能看到WiFi并输入密码，但扫描/选网很慢、连接失败。日志硬件扫描只完成1次/BSS18，后续只是12秒UI请求超时；认证载体gtsgpulaunch117在执行main前被AMFI enforcing/type1/c8拒绝。metadata191替换launcher hash时把原category5丢成0，supplicant hash也是category0，均未获得正确角色。不要通过绕过AMFI来修；现有build-gts-owner-policy119.py明确原角色为init-owned service5/ordinary helper7。另有三次ioctl20 len856直接EINVAL，当前copy_association仅接受592/656。这不是密码校验失败，尚未进入认证阶段。

v193：work/inspect-assoc193.py只读解析原始21H461 IO80211。__performAssociation=1dfd9a31c，实际请求0x358(856)字节，SSID长度+0xc/SSID+0x10/BSSID+0x30/key版本+0x38/长度+0x3c/cipher+0x40/key+0x48，16位auth lower+6/upper+8，等同legacy前缀加长尾。__dispatchAsyncAssocEvent=1dfda81d8的调用者__eventRead传原kernel event+0x28（已跳过24字节kev header和16字节ifname），读取3个44字节record（BSSID+16），extended status在payload+0x94；真正结果另查ioctl21。__errorForAssociateResult映射1成功/9超时/21无效PMK。新增准确856结构和152字节完成事件，仍支持592/656。

v193保留192缓存/签名/目录、191MAC。launcher category5；独立签名gtswifilaunch193 category7运行原有重试supervisor；原supplicant category7作为普通子进程。不能让category5载体self-spawn作为普通helper（init-parent角色不同）。addon新增helper为17文件，provider允许17，fresh merge19，kern_exec安装/挂载允许19，避免再次丢GPU包。控制器未就绪且有真实BSS时100ms回调现有缓存，无缓存返回EAGAIN；关联无控制器及时返回EAGAIN，避免空等。新增scan耗时/真实扫描计数、control attach/detach以及启动120秒内控制状态日志。stage193.py/userspace193.py/build193.py/compact193.py/pack193.py串行构建发布中，尚未真机确认认证/关联/DHCP成功。

v193已发布AP，SHA256 e7ca09311e3a7a626b7d3baacc69707a2ca681b69579e61124447dab7fe29506。真机连接39，认证载体/辅助程序启动成功，控制session1，32+请求。真实扫描3次/BSS31；用户确认连上，日志join17 lower1 upper8、join finished result0，DHCP四报文成功：10.10.10.124/24，server/router10.10.10.1，DNS10.10.10.2。网关ARP双向通；后续收发IPv4持续增长，无TX拒绝或RX错误。用户称Safari一直转圈、路由器页不进、搜索建议可用、状态栏WiFi灰色带转圈，时间不准且日期设置页进不去；随后路由器后台Google请求成功，说明不能再归因无线收发失败。用户最后又指出拿到路由器可用状态很慢，保留该问题继续检查DHCP/状态/计时。

用户新增任务：高热高功耗，同时同步Metal上游优化，记得“metal fast”。查当前代码旧AdrenoMetal a0f0287，实际桥接仍v122；最新上游73d582fd4d5772b1f5fa83581a25077a16f2b6cd，优化开关名metal-flow（bits1降低线程/2commit提交/4流水线预热）。core构建脚本最新7d85ede80092050f4d87ac7229bb605ce07fb（实际完整值见work/gpu194/upstream.json），translator固定555b13d57e09bff70996a88cff64f1275256d5cf。独立源码目录/home/zc4777/unixnu-work/tools/gts-metal194，prepare-metal194.py已经编译成功iOS17 Rust archive207945960字节；compile-metal194.py最新前端已编译成功；link-metal194.py签名新桥接17.5MB/191导出+新前端。保留原Turnip sysmem,nocb（GMEM颜色修复未同步，不能盲开GMEM），flow3启用编码/提交、关闭后台预热以观察热，compile-on-asking-thread1、single-sample1。旧checkouts未覆写，core git fetch获取refs但未pull/checkout。不要再fetch递归所有子模块浪费时间。

高热证据：实际电池3.61V/-2.639A约9.5W额外输出，USB500mA输入仍不足。GTSDCVS164不断3/348到8/680MHz reason6 Wake切换；旧策略唤醒频率按当前值翻倍、每次触摸保最高频1秒。v194把空闲floor降到已列出的stock220MHz(index1)，touch最低475MHz/index5保持80ms，wake固定401MHz/index4保持50ms，实测饱和仍允许680MHz。IFPC/HWCG尚未开启，不声称功耗等同原Android。

用户要求优先用UniXNU现成时间方案。已找到ArmDTPlatform最新e8bd8d5de395c6cbc00d762c1bef57dbd15a448d（9089404日历不早于kernel构建、6efa85b跳过无RTC30秒等待、e8bd8d5板级时钟注册）。stage194.py把其ArmDTPlatform.cpp原样同步到core/drivers/ArmDTPlatform；tree此目录原本就是指向core的symlink，编译已通过。native kernel version确为2026-11-13 CST，floor减1天；不是准确RTC/NTP实现，首次开机日历从构建前一天开始，待系统timed校正。不要说已完整修好精确时间。

发现Safari具体源码漏项：native_gpu_addon_prepare的probe122活动分支return先于共用native_cryptex_os_view/native_ls_store_drop，长期跳过原有WebKit cryptex路径挂载。finalize194.py在这个分支接回两者、成功stage5才清LS缓存，marker改ls-store-rebuilt-web194，输出GTSWEB194 cryptex-stage/error。没有证据证明是GPU或实际页面成功，需要真机。新增work/GtsNetwork194.mm，由独立helper启动utility线程，最多等120秒en0地址，然后记录日期、接口/SC动态状态、WebKit路径存在、Safari/WebKit/timed/DNS进程，依次HTTP10.10.10.1、HTTPcaptive.apple.com、HTTPSApple测试，各12秒上限，仅输出状态/字节/错误码，之后80秒进程采样。启动载体新增Foundation/CF/SC/objc/libc++合法依赖及签名，仍service5/helper7/supp7。userspace194.py成功，源代码已写入板级package。

v194打包空间方案：新桥接以libgts_metal_bridge194.dylib独立名字加入bootaddon，避免userdata固定补充库末尾覆盖新版。boot文件18，fresh+2=20；finalize194.py允许provider18/16MiB（包13,926,784字节，小于loader已知64MiB上限）及kern_exec20。没有改userdata固定hash/内容。旧pad.bin原24MiB全零，原FAT84MiB只有2.88MB空余容不下新桥接；pack-audio194.py把addon分配进原24MiB前置预算，pad缩为24MiB-align(addon)，addon先于kernel，kernel起始offset必须与v177完全相同；FAT仍84、boot仍96。无重叠FAT链/别名，无扩容。pack194.py调用新wrapper并允许pad.bin唯一新增差异。打包尚未运行，需看内置offset断言是否通过；若失败只修分配顺序，不要扩大FAT。

当前运行session97452：link-metal194.py已成功，finalize194.py已写patch，build194.py && compact194.py编译最终带WebKit/20文件修复的kernel；之前67056那次kernel成功但还未包括WebKit和20文件，禁止用旧中间产物打包。后续等97452 exit0再运行pack194.py，构建打包完立即给用户，勿再单独离线二次校验。当前所有v194文件在work/gpu194（不是wifi194）。

v194最终AP已发布，SHA256134a88b86883fdb69a1e92ca2196dadf889a2fb19ee1662cde8b08090527237a。pack-audio194.py原填充预算重分配成功，内核起始offset与v177一致、FAT84/boot96MiB。真机连接40，从8590737开始：native GPU三项渲染测试全通过、IOAcceleratorES发布、调频floor1/220及touch475生效。但GTSEXEC122 refused files20 failed1 error22 stock-cache1，整包挂载被拒绝，所以新版Metal、启动载体、WebKit挂载均未执行，用户报告GPU没工作。没有Plugin/Metal加载日志；不能归因新Metal runtime渲染回归或GPU硬件坏。原安装器单次vn_rdwr(IO_UNIT)传整文件；新增桥接17,526,688字节，是唯一新增的大文件。当前日志没记录失败文件名，尚不能证明APFS具体16MiB限制；大IO是首要嫌疑。

v195已开始：work/stage195.py保留v194所有用户态/metadata，仅修改kern_exec安装器为64KiB带偏移的分块写入、每次检查resid，最后仍统一setattr/fsync；增加逐文件inflate/install/write错误和写入进度日志GTSINSTALL195。原先失败会保留错误并拒绝全部挂载的行为未放宽。work/gpu195目录，build195/compact195/pack195/pack-audio195由194对应脚本复制更版。运行session31492串行stage/build/compact/pack，成功后直接交付outputs/boot-wifi-driver-v195.tar及F盘out，不做单独二次离线校验。需等新真机日志确认大文件安装是否恢复；用户仅问看日志但此前持续授权修复构建交付仍有效。

v195最终AP已发布，SHA256 41aca5fd15d489a40acf20269dbe9a9f1f352c5d85c1df2f6daa835000022559。真机连接41从8768694开始；截至8944419采集器waiting/PID7868仍运行，勿抢COM4。新增逐文件日志证明失败在libgts_metal_bridge194.dylib的inflate阶段（size17526688/packed8339379/error22），并非vn_rdwr。整包20文件中1失败，GTSEXEC122拒绝挂载，Metal/WebKit/网络诊断均未启动。旧Turnip本身17762704字节更大，不能继续声称16MiB磁盘写限制为根因。

work/probe-inflate196.py使用v195实际最终ARM64内核的inflateInit2_/inflate/inflateEnd运行Unicorn（只mock分配、memcpy/memset和VFS），失败文件单次Z_FINISH和64KiB流式均完整成功，输出SHA256 83e1ec546db129cea6b25480cde6204cfaf8f43572a9bff058b89d7e897de507。继而实际native_gpu_addon_install控制流程（fresh provider被mock为0，仅18 boot files）全18文件输出逐字节一致、failed0/error0。报告work/gpu196/real-kernel-inflate.json；不能说模拟测试已重现真机故障。

v196采用有界输入/输出64KiB Z_NO_FLUSH循环，保留精确总长、STREAM_END、无尾随数据约束；末尾用1字节隔离sink处理空文件及精确输出边界，任何超声明大小仍拒绝。增加原始zlib返回码、total_in/out、错误消息、解压前后压缩流CRC32。GtsUserdataGpu169在读取boot包及memcpy后各核验固件内嵌SHA256，防止静默接受损坏；包内容和信任缓存仍与v195逐字节相同。预期新bridge压缩CRC32=d199a3fa，旧Turnip=c44a31cb。work/test-stream196.py提取实际修改C函数编译执行，41个实际文件/边界/截断/尾随/校验坏案例全通过、输出guard无破坏（host zlib，区别于真机）。这是缓解与细化定位，尚未证实根因或真机恢复。

当前session4357串行build196/compact196/pack196，成功后马上交付outputs/boot-wifi-driver-v196.tar，不追加离线二次校验；若构建失败只修报错重跑必要步骤。源码和metadata在work/gpu196；未动充电/WiFi/Metal用户态配置、userdata、引导尺寸。原v195分块写保持。下一轮真机关注GTSADDON196 boot/copy valid、GTSINFLATE196结果/CRC/message、GTSEXEC122、GTSDESKTOP144、GTSWEB194、GTSNET194。

v196成功发布SHA256 2e9bbeebad6fbc8f02c8ecfd391408bacf6d7ef24d8a7f1f33d13f421d33994a。真机连接42从8944419开始，COM4 connected；日志GTSADDON196 boot bytes13926784实际SHA=e7250c0a866e61a9b75c0db6407f6b2e2228caba90a8e139bc501b40c6efa7ae，预期170172cedd77d4ee5007bfe6cb9e5b466319e2c6d721300e6946c3bca9124664，valid0。拒绝发生在解压前，GTSEXEC122 files-1/error80。WiFi扫描22正常但control session0/无法加载认证helper；Metal用户态仍未挂载。还需区分内存字节不符与大输入SHA实现问题，不宣称已确定具体覆盖来源。

v197已实现：work/GtsUserdataGpu197.h +stage197.py，目标package/GtsUserdataGpu169.h。保留kernel SHA日志，同时用GtsWifiFirmware178.cpp新加的gts_addon_hash197包装NativeAdrenoSha256（与已真机验证的20MB WiFi固件相同实现）独立验证。启动副本不符时，只读native_ufs_part_find("boot")，校验ANDROID/v2/page4096/84MiB ramdisk和所有范围，分512KiB读固定连续addon区域，并核对完整签入SHA256；只有验证通过才恢复/合并和执行，错误boot或读失败仍拒绝。重载成功逐字节比较原内存，输出不同字节数/首末位置；可继续定位具体覆盖。使用RAII释放临时buffer，移除旧4KiB栈header减少栈占用。userdata补充库原hash/内容不变；修复只读当前boot，不写分区。原v196流式解压与v195分块写保留。

v197 layout来自v196已打包metadata（包不变，kernel固定offset）：outer ramdisk start1490944，addon FAT偏移11941888，boot绝对偏移13432832，长度13926784，cluster10981..24581，unit1024。pack-audio197增加程序集成断言：addon连续、首末cluster和byte offset必须匹配签入的读取布局。kernel原offset25869312、FAT84MiB、boot96MiB保持。work/gpu197/metadata/reload-layout.json记录编译输入。

用户再次明确：不需要构建后的测试，直接给我。已回复按要求打包完即交付；没有再启动host/ARM模拟或刷机后验证。当前session20009正在build197 && compact197 && pack197，需等待完成后立刻输出outputs/boot-wifi-driver-v197.tar（也复制F盘out），不要额外二次校验。v197未上真机，不声称GPU已恢复；交付仅AP、保留userdata。不要重新打开或占用COM4。

v197已发布，SHA2564786203df1a1b3ee9a525929be3c8a7415ab8e179ea7435db424ad7cf920e25f。真机连接43从9188460开始，采集器PID7868/COM4 connected。boot-kernel与boot-native均得到e725...a7ae/valid0，独立算法一致，已排除只是SHA实现误报。boot-ufs读到预期170172...4664/valid1，boot LUN0 first152448，实际重载成功。不同字节6300199，首6936576/尾13752327，首old00/new90。copy校验valid1。4个大文件全部流式解压返回1，bridge完整写17526688/error0，GTSEXEC122 files20 written1 same19 failed0 error0 programs5/0 cache5/0，extensions5/0。GTSWEB194 cryptex-stage5/error0，LS缓存-2。Metal194实际加载backboardd，成功submit到2880/更多，Desktop144首帧verified1/failures0。WiFi supervisor已启动/control session1，扫描到36网络，读取时尚无join/DHCP/GTSNET194（探针等待IPv4，勿误判未加载）。没有最新panic证据。

剩余GPU错误精确定位：GTSDESKTOP161 failure=2040... method2 status=e00002c7 arg0=5000000。脚本scripts/gts-desktop-compat144.py会把所有非成功接口计入failure，method2实际NativeAdrenoMethodBoAlloc，而非Submit(5)。请求0x5000000=80MiB，package/GtsDesktopPolicy144.h旧GtsDesktopBo144=64MiB直接拒绝。在用户面前已更正为显存分配失败。native核心maxBoBytes()按window_bytes_返回，该桌面窗口2GiB；query向Turnip本来就报告2GiB。v198将板级单BO上限设为GtsDesktopVa144(2GiB)，与原生scope/query一致；保持原核心对范围、alignment、allocator和内存压力的检查，不预分配2GiB。避免随意把上限改128MiB后又与query不一致。

BinaryArchiveMiss(fixed_frag_lph_cph)仍有，当前不能自动认定其致命；新前端实现MTLPipelineOptionFailOnBinaryArchiveMiss，系统可能先尝试cache-only再常规编译。勿忽略真正80MiB拒绝去盲改缓存错误。GC调频floor220/401/475生效；frame cadence某30秒区间31fps，之后9.3fps含静止期且有CPU copy，不能称真实稳定120fps或GPU彻底稳定。

当前session98601执行stage198/build198/compact198/pack198。build exit0，正在后续打包。目标outputs/boot-wifi-driver-v198.tar，完成立即交付，不添加构建后的任何独立测试（用户反复明确）。v198只有板级BO限制变化，metadata继承197、boot恢复/stream inflate保持；reload-layout.json同包布局不变。不要再fetch/rebuildMetal用户态或改WiFi充电。源work/stage198.py。最终答复应突出：v197已恢复Metal加载；发现80MiB请求被64MiB旧限制拒绝，v198对齐上限；仅AP保留userdata，实际改善待刷后日志。

新任务：用户要检查上游CPU/GPU/内存可同步项；执行work/audit-upstream199.py，fetch --no-recurse-submodules，只更新refs，差异保存在work/upstream199。CPU93a5030->d90e457七提交主要sharedIRQ和idle/IPI/timer统计，不是DVFS；Adreno740 a9a2cbb->54b41b8有43项新改；ArmSmmu4K83969cd已最新；ArmDTPlatform实际文件已与e8bd8d5一致。RamBlock00a6e5d并发Data、ShengUfs b6fe07b八命令并发/写缓存/验证表分页缓存、GopFramebuffer b0d812d fence交换值得后续合并。DarwinBoot5243c68排除区/外部RAM交接需与XNU/GPU池成套，官方README标未真机，未混入这次修复。完整清单outputs/上游同步清单-2026-11-13.md，含主源链接。

期间用户报告v198很卡、上滑回锁屏。COM4连接44从9476186开始，已保存work/last-live-198.txt。v198 BOAlloc80MiB拒绝已消失；真实故障GTSFENCE162 wait-failed fence37/observed0/newest37，SMMU gfsr0/fsr80000402/FAR0100d000/0/FSYNR1e0002，method6=e00002ca、随后method3=e00002d5。backboardd58->251->290，SpringBoard27->255->292，证明确实桌面重启。FAR位于GMEM(0x1000000..0x12fffff)，具体命令起因未证明，不称缓存miss就是致命。

另发现此前Metal194同步不完整：当前board/package/GtsDesktopPlugin144.mm源仍明确load libvulkan_freedreno.dylib（来自userdata两库补充包），未选择boot包内libvulkan_freedreno_gmem166.dylib。老166prepare用workspace另一份插件，后来194从board旧插件重编，丢失选择逻辑。已向用户明确承认并补齐配套Turnip。

v199：work/prepare-turnip199.py隔离构建/home/zc4777/unixnu-work/tools/gts-turnip199，最新core7d85ede的adreno-compiler-inputs.json实际Mesa85fda3b/完整23补丁，包含latestGMEM memory-side-swap、共享shadercache、const空间优化、retired-cache-miss回收、device-after-restart。gpu-metal-vulkan-inputs另一个manifest仍c823a83不要拿它当实际builder版本。初次git clone --shared因partial/promisor历史缺失失败，已改git init+objects alternates+同source shallow+sparse index，checkout时两个.github缺blob警告但exit0；后续源码patch identity和真实ios构建成功(session77066 exit0)。旧source/build保留，禁止reset/clean原checkouts。

work/stage-kernel199.py对core/drivers/Adreno740的4文件移植兼容a8fa18f/031f35c：NativeAdrenoMemory.h shared_+declareShared+quarantine跳过shared；NativeGpuContext所有11共享buffer在Prepare前declareShared；NativeVm ObserveStreams的ArmSmmu4KFault只记录为globalfault而保留其他route/config/table失败，helper用const引用避免参数求值顺序读取未赋值routes，routes全部零初始化；NativeSubmit release跳过已经poison的非kernelVM，保留其refs。没有完整回退所有最新版，未实现三星完整硬件restart。板级gtsGpuHealth85仍遇FSR故障直接失败，并且未注册native_adreno_set_restart，因此不要宣称故障恢复完整！这个缺口后续要接真正Samsung硬件复位，不能仅清FSR/伪造fence。已在清单写明。

work/userspace199.py：Turnip新签名libgts_turnip199.dylib，插件明确选它；不再TU_DEBUG=sysmem,nocb，而为nocb（允许按pass选GMEM），维持flow3/single-sample/compile-on-caller；库含正确GMEM颜色补丁。保留已有73d582f前端对象和bridge194，不重复编Rust。签名/role/boot包meta在程序集成时更新。旧固定路径代码签名vnode避免方案：18个boot记录中GPU相关改为addons199/NativeAdrenoMetal.bundle/*，其它wifi/audio/cache路径不变；两补充库仍在addons旧目录，未动userdata。kernel活动probe122分支把extensions144源从/private/var/ngpu/addons改为addons199，系统侧/System/Library/Extensions/NativeAdrenoMetal.bundle保持原名，避免修改IOGLBundleName/ABI。补丁zzzz...gpu199-bundle.patch已加入series。最初误拟改整bundle名字，命中断言后已修成versioned父目录，未打包错误方案。

v199 addon18/merge20，bytes13779688，SHA868f3765584ba747571740d9bb7e85c4344359395c51a087e2c991c10d1673cd；FAT addon偏移12089344，boot绝对13580288，firstcluster11125/last24581；kerneloffset25869312保持，newmetadata/reload-layout与GtsUserdataGpu169.h中的签入hash/bytes/offset均更新。用户反复不许构建后测试，当前session37445串行userspace199/build199/compact199/pack199，已kernel199 exit0、native compaction成功，等待pack发布。不要追加任何独立构建后检查或模拟；发布后即给outputs/boot-wifi-driver-v199.tar，只刷AP保留userdata。v199尚未真机，不能称已解决上滑重启/发热。最后评论已说明Turnip构建完/内核构建中、效果待真机。完工答复应兼顾GPU现象和上游清单，简洁给AP与清单链接、未二次测试、运行未确认。

v200 2026-11-14：完整上游同步与三星适配正在最终构建，详见 work/gpu200/BUILD_PROGRESS.md。完整核心/显示 standalone 已编译通过。最终链接先缺 native_gpu_dcvs（已接真实调频线程），再发现新 ArmCpu 与旧 BootStubs 的 armcpu_spi_mask 重复（已移除旧失败桩）。当前 session38098 运行 build200 && compact200 && pack200；发布目标 outputs/boot-wifi-driver-v200.tar，完成即交付，不追加构建后测试。新18文件包13779672字节/SHA0905265420f0b8b8e54cf891c13f613787fff25bed2464f94d70517ce1d7dcdb，其他布局参数同199。用户态 addons200 路径、Metal flow7/Turnip默认binning。外部RAM pool未注册，DarwinBoot仅源码快照、UEFI未改；不宣称全局应用GPU、CPU DVFS、实测降热或已消除重启。GPU新runtime IRQ332/CP表切换2/双环抢占2/真实复位恢复/HWCG，实际日志待刷机。

v200已发布SHA5ef9e19304d7071e7341df2da74b322ab5d701ee2c9eccb25abc6dbe54182bf5。用户报告帧数很低。2026-11-14读现有collector7868不抢COM4，第46次连接start10042003，保存work/last-live-200.txt（初次353651字节）。GTSUP200 ready1/tablemode2/rings2/preempt2/irq0，METAL200加载，GTSEXEC20/failed0，backboardd58持续提交>9480。GTSUP200 restart1为启动；后续2/3/4 completed24/131/9478三次真实恢复均成功。缺少现场原因，不能称全由频率导致。GTSFENCE162旧trace已删除因此没SMMU现场。近期GTSPERF65延迟均值7.3-35.5ms、最大280ms；不是实际FPS。

定位v200自己引入的调频回归：fix-dcvs200.py把GMU AO GPU_CX_BUSY_MASK误从ff000000改ffffffff，混淆了GPU RBBM PERFCTR busy mask。日志所有busy-us0，频点220/401反复。Linux torvalds/master a6xx_gpu.c1271行及完整sheng reference1904行均ff000000。v201恢复GMU mask，在GPU每次真实reset后rearm mask/select/enable，并每10秒GTSDCVS201 sample输出真实ticks、busy、mask/select/enable/freq。恢复策略未放宽，publish overlay增加GTSREC201 begin/end fault/FAR/syndrome/dead/outstanding及result/replayed等。

work/stage201.py已执行，当前session30824串行build201/compact201/pack201。只内核修改，metadata201完整继承200，addon签名/bytes/hash/offset不变，无用户态重编和userdata操作。继续使用gts-upstream200 overrides（勿全局替换tools/gts-upstream201）。board/scripts/gts-runtime200.py包含201恢复诊断，board/package/GtsGmuGx84.cpp新configureBusy201、extern gts_gpu_dcvs_rearm201，GtsGpuRuntime200.cpp调用rearm失败fail8。原v200构建文件保留，201before201备份。完成后马上给outputs/boot-wifi-driver-v201.tar及F盘out副本，不追加构建后测试。说明outputs/v201-低帧率修复说明.md。无需确认或再占串口。collector read-only不支持命令，不能要求通过它write命令。

v201已发布SHA2428d9dab8fe64ff65ccaaebeef9d68bad79e3b8fa35432278cad5f0f6821b67。用户新报卡死，读collector原文件不占串口，连接47从10560702开始，保存work/last-live-freeze201.txt初223794字节。内核/触摸/音频/WiFi/充电仍活，backboardd58与SpringBoard27存活。v201 maskff000000/select20/enable1，忙时间真实增长、最高680MHz/10s busy48%，说明上一轮负载计数器修复生效。

真正新停止点：日志2434行 GTSDESKTOP161 pid58 failure1 method5 statuse00002c7 us0 arg032 arg10，之后58再无Submit，其他114/268还短暂提交至4440。arg032是hex50条IB，非超过128；不能误说count超限。Unsupported/us0在GtsDesktopPolicy144入口直接拒绝，随后BoImport method16 NotPermitted为后续错误，没新REC/GPUhwfault。上游Turnip darwin_submit_chunk遇非Busy Submit错误直接vk_device_set_lost导致桌面停绘；frame52 completed仍增长但copy-calls停1747/真正GPU idle。原板级额外b.bytes<=1048576+sum<=4194304，核心Submit每IB20bit<=0xfffff*4并验证VM归属/读取权限/映射范围，无4MB总量限制。现有旧日志没各段bytes，不能声称确定哪一条旧限制命中。

v202 work/stage202.py执行完，去掉这两个旧字节cap，保留ABI/count/reserved/wait上限/对齐/窗口/未用尾部0检查，让原生核心验证每BO。gts-desktop-compat144.py增加GTSSUBMIT202数量/bytes/largest/old-single-cap/old-total-cap/wait-ns/status定期和报错日志。native kernel only；metadata202全继承201，addon/hash/layout不变。当前session92302串行build202/compact202/pack202，构建结束直接交付outputs/boot-wifi-driver-v202.tar及F盘out，不追加二次测试。来源说明outputs/v202-桌面停更修复说明.md。

另独立启动抢占问题：GTSREC201 begin fault0/dead2/outstanding1，restart2 completed24，done status0/guilty0/replayed0/stranded1/info9/17/18/0，属于首个双环切换timeout。上游recover成功后preempt_dead保持fallback到high ring；之后几千次Submit成功，和此次50IB入口拒绝分开。未修复其底层切换原因，不声称全局抢占已真机稳定。

v202已发布SHAf51d7aa135a2644c30307035afd0412c98970d225f044c0ef9bc4eebb0ce0d8b。随后用户帧数低，连接48/start10901472 snapshot work/last-live-fps202.txt。30s交换17.7/24.0/25.9次/s，面板120Hz。GPU负载正常频点220..680。真实SMMU fault80000002/FAR01754000/0、FAR0ad11080/1，两次恢复均成功，startup仍dead2切换timeout；不能归因WiFi。大多数桌面submit3..5ms。全部观察GTSSUBMIT202 old-single-cap0/old-total-cap0。确认upstreammaintainImported按每段调用维护，physicalspan多为4K时每段仍有屏障，跨段batch是安全明确优化。

v203 work/stage203.py已编译发布SHA68dab780121f16644f6d48e80e31ad591fe8e95a6c36933d595c7e29f2d37c5f，kernel54456320。tools/gts-upstream200/Adreno740/NativeAdrenoCpu.cpp增加gtsMaintainPhysicalSpans203，跨scatter边界每最多64页一次DSB对，保留pmap_valid_address、phystokv保护、cache op及末尾同步；Memory::maintainImported调用它。没有改WC重断言/跳过缓存/启用IOcoherent。board GtsGmuGx84.cpp每10s GTSGPU203输出upstream native_submit_us阶段均值和cache/页属性时间、内存；GtsGpuRuntime200.cpp恢复前GTSSTALL203/GTSCP203输出已有snapshot。前态gpu203/before203。metadata未改，用户态无变化。user不许构建后二次测试。

新用户看看日志：连接49从11267788，snapshot work/last-live-203.txt 初199366字节。活动GPU203均值594/929us（publish527/860us，reassert12/13us，ring49us），10s cache流量3429/7059MiB。后台期792subs mean288us。第443次backboardd58 Submit被Unsupported/us0拒绝：count15 bytes29692 max8792、oldcaps0，说明此前只删字节cap不够，不能再称字节cap根因。之后58停止submit，其他143/253继续；owned内存升到1501MiB。启动首个抢占deadline仍dead2，恢复成功；本次活动无新SMMU故障。

v204 work/stage204.py已执行：GtsDesktopPolicy144.h桌面Submit只保留固定ABI尺寸入口检查，完全交给原生UserClient/Submit去检查count/reserved/queue/BO归属/映射/权限/CP长度；错误仍返回，绝非忽略核心错误。旧规则变为gtsSubmitLegacy204只读诊断位mask，gts-desktop-compat144.py每次submit观测旧判据，命中输出GTSADMIT204 first8/每120及错误，含badindex/handle/IOVA/bytes/nativeStatus。新增说明outputs/v204-日志与提交入口修复.md。保留203性能优化和诊断。metadata204全部继承203，addon/sign/hash/layout未变，所有local-module仍tools/gts-upstream200，不要盲改到204或重跑stage200丢新适配。

当前session10287 build204成功exit0/compact成功，正在pack204；最终outputs/boot-wifi-driver-v204.tar并F盘out。观察发布完成立即交付，不加测试。尚未真机证实解决误拒；旧规则具体字段由下一版日志GTSADMIT204确认。旧guard包括unused-tail零、count、timeout、handle/bytes/align和2GiB窗口；不要在未知字段时再猜是IB数/字节上限。完整Native核心能独立保证任务内存隔离与CP长度。

v204已发布SHA3446d6a63e184fd2dd6a4a253b9ff238189d5b4506608d8e57fca8b08f730ce9。用户桌面左右滑还行，设置上滑返回卡；异步问首次还是反复，用户回答“第一次最卡，之后改善”。读取连接50/start11637918，work/last-live-settings204.txt 初243906字节。无GTSADMIT204/无GTSDESKTOP161 failure/无活动期REC，仅startup首次低环切换dead2。active30s completed2014/30=67.132次交换/s（不能称设置退出动画FPS）。CPU均值0.78..1.47ms主要publish0.71..1.41ms，10s缓存39..73GiB重复维护；freq正常615/680、busy31..41。cache-writable1 candidate0，旧Metalflow7已启用历史pipeline-records后台预热。

发现缺接上游PrimeShaders.h系统shader primer，当前board三星plugin一直没启动该线程。v205 stage205.py：上游73d582f Primer复制到board/package/PrimeShaders205.h，只内嵌QuartzCore.framework/default.metallib列表，避免FTS扫描。沿用上游库/函数持久进度、bad/current/resume、buildkey；TurnipUUID suffix适配libgts_turnip199.dylib。kQuietCommits8->0，删除忙10秒强编；首个实际GPUpresent完成后再等无commits2s（后台等待、不挡UI、不固定90s），QOSBACKGROUND/8MiBstack运行prime::run delay0。持续操作暂停后续编译，正在编的一条仍可能有开销。不是伪造缓存命中，不能声称所有首次变体免编译。

GtsWarm205.inc实际插进plugin，增加初4分钟每10秒GTSMETAL205 selected telemetry：T pipeline/T compile/VP/SC/SCb/PR/FL（runtime自带统计），GTSWARM205 queued/start/done。已知BinaryArchiveMiss问题文本只打前4次，其他错误照旧；kernel GtsGpuUserGate113 textline cap64->1024，防止统计被丢。现有flow7/compile-on-caller/single-sample保留。未改GPU核心调度或Coherence，不跳缓存维护，未接不相关CPU/USB/WiFi/charge。背景函数有每函数autoreleasepool，错误/进度按上游。

work/userspace205.py从200构建脚本精确适配，复用frontend194.o/bridge194 dylib/Turnip199，重编+签名plugin并把primelist用ld64 -sectcreate __DATA,__primelist嵌入。编译成功。trust替换gpu200/userspace-build.json plugin_cdhash091dbbad24a6b8f9ce1f4b378114fbd4211643a0，新GPU bundle父目录addons205，Info版本205。新包18/merge20 bytes13793736 SHAa04f277ef8cc39422e0c2b78cbff3201c3b68833d3a678c822e179533b3e1107，FATaddonoffset12075008、bootaddon13565952、ramdiskstart1490944、cluster11111..24581、kernel25869312。kernel.headerGtsUserdataGpu169.h signed hash/len/offset同步，kern_exec活动extensions144 adds addons205 via新的gpu205-bundle.patch/series。userdata未重刷。

当前session87841 stage/userspace/build205/compact205/pack205：kernel build exit0，compact成功54456320，正在打包。等发布即给outputs/boot-wifi-driver-v205.tar（F盘out另份），不要构建后二次测试。说明outputs/v205-首次动画预热说明.md。首次原因是基于反馈和缺失预热线程的推断，新telemetry尚需真机；startup抢占超时独立问题仍未修。务必不宣称稳定120FPS/已经消除首次卡顿/缓存全部预热完成。现用所有module overrides仍tools/gts-upstream200，别盲重跑旧stage覆盖203/204/205改动。
