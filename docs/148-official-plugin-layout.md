# v148 官方参考与本机差异（2026-11-12）

当前设备：SM-X910 gts9uwifi，SM8550/A740，iPadOS 17.7.11 21H461。

- 官方 GPU 接入指南要求发现、连接、管线、渲染、呈现分别成功；iOS17有对应构建命令。https://unixnu.com/porting/gpu
- 官方构建脚本把 libadreno_metal_bridge.a 静态链接进 bundle，把 Turnip dylib放在 bundle 内，动态库单独签名。https://github.com/UniXNU/UniXNU/blob/main/scripts/build-adreno-metal-plugin.py
- 本机v147插件却有 /usr/libexec/libgts_metal_bridge.dylib 的装载依赖，Turnip也从 /usr/libexec 打开。root记录器成功不能证明backboardd沙盒能读取这些路径。v148对齐这两项布局；未声称已证明其就是backboardd缺少入口的唯一原因。
- 小米Pad6（pipa）的维护记录称，同为iPadOS17.7.11，自测与发布是两个状态；带publish文件时backboardd通过Metal绘制锁屏，记录了GPU scanout回读与桌面翻页帧率。这是可借鉴的同版本接入实例，不表示本机缺的是相同marker。我们的自定义插件没有publish文件门槛。https://github.com/xVanTuring/UniXNU-pipa
- SurfaceDuo2（zeta，不同SoC/OS）维护记录发现只允许backboardd会把Mercury壁纸进程挡在外面，随后还碰到对象表、地址空间、缺失接口和提交背压问题。只能参考问题类型，不能直接移植其ABI或地址。https://github.com/none24smu/UniXNU-zeta
- alioth维护记录既有GPU呈现成功仍比CPU慢的观察，也有compute/render/import通过却屏幕黑的阶段记录；因此不能把有GPU帧等同于正确画面或流畅。https://unixnu.com/zh/devices/alioth

当前本机实机证据：v147连接11，原始日志1737829字节起，最新快照1916663字节；root记录器preflight/load均成功并取得principal。未观察到backboardd插件入口或GPU界面帧；已有CPU路径80次swap全部接受/完成，72次复制，最近统计提交到传输平均58238us、最大92197us。不是锁屏动画FPS测试，不把这些统计泛化为全系统帧率。未找到与本机完全相同且根因已确认的公开记录。

v148：沿用v122实机已用过的同一静态archive（哈希一致），没有重编译/升级运行时；Turnip可执行节不变，移至bundle内并移除不属于动态库的空权限块，安装名改为@loader_path。原内核、GPU策略、桌面/锁屏真实呈现逻辑、UEFI/DTB保持。静态库增加空间后内部FAT由84增至88MiB，boot仍96MiB、pad仍24MiB；所有原检查保留并核对修改范围，最终FAT/boot/tar验证通过。构建通过不等于实机已接入。

范围限制仍明确：内核和插件当前只接受backboardd作为系统GPU客户端，其他应用/壁纸客户端还未全面开放；v148不把这个范围冒充“整个系统”。待实机确认系统合成器真正加载与运行后，仍需按官方每进程设备、独立地址空间和队列路径处理其他客户端。
