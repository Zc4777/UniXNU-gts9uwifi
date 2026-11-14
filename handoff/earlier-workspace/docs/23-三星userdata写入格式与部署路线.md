# 三星 userdata 写入方式核对（2026-11-10）

## 已查证的资料

1. [UniXNU userdata 官方指南](https://unixnu.com/guide/userdata)：核心产物是含原始OS/SystemOS窗口的raw根镜像，必须使用目标机GPT几何。这并不等于三星Odin能够直接写入raw传输容器。
2. [UniXNU SM-T970官方设备记录](https://unixnu.com/devices/sm-t970)：有明确的root recovery下ADB连续写入、sync/flush并完整读回SHA256成功记录；该设备的LZ4/USTAR包“已准备”被明确区分为尚未验证Odin兼容。它是可参考的备选部署路径，不能把其成功直接算成本机成功。
3. [SM-X800 Tab S8+作者记录](https://github.com/aaronsb/sm-x800-linux/blob/main/README.md#flashing-gotchas)：要求userdata使用img2simg生成的Android sparse，记录raw ext4写入失败；要求进入新的下载会话。
4. [SM-X700 Tab S8作者安装步骤](https://github.com/kubierend/sm-x700-linux/blob/main/docs/INSTALL.md#3-flash)：先img2simg，再写USERDATA，重新进入下载模式再写BOOT。
5. [AOSP sparse格式定义](https://android.googlesource.com/platform/system/core/+/refs/heads/main/libsparse/sparse_format.h)：magic0xed26ff3a，v1，28字节文件头，12字节块头，RAW类型0xcac1。

## 本机证据

- v32被Odin3.1401在File analysis阶段报LZ4 invalid。压缩块默认4MiB，与原厂1MiB不一致。
- v33已通过分析并进入boot.img/userdata.img写入，随后Complete(Write) failed。不能确认userdata完全未写入，也不能从Odin失败认定XNU的UFS驱动又坏了。
- 本机D盘原厂AP固件中的userdata，解压前4096字节确认header为Android sparse：magic0xed26ff3a、v1、4KiB块；因此不能把raw镜像单纯LZ4压缩当作已验证的三星userdata传输格式。

## v34修正

`out/AP-unixnu-root-v34-sparse.tar`：userdata先转成标准Android sparse，再按原厂FLG6c/BD60（1MiB块、有内容长度）LZ4压缩；boot沿用v33的压缩数据。

sparse只使用有明确内容的RAW块，不用DONT_CARE，不依赖保留目标旧数据。完整验证LZ4解压+sparse展开后9,457,106,944字节的SHA256与v32原始根镜像完全一致。内核、签名策略及原始系统卷内容均未改变。

这证明传输容器回转一致，不证明Odin已接受或设备已完整写入。须在一次全新Download Mode会话中测试；不勾Re-Partition。USERDATA覆盖授权仍有效。若仍被拒绝，后续按T970记录评估本机root recovery/ADB能力，只有确认机型、目标分区、容量和未挂载后才写，并完整读回，不把别机分区路径硬套过来。
