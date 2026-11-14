# v38 原版 launchd 已执行与 v39 SystemOS 缓存接入

v38 真机已通过根卷认证、launchd/dyld 签名检查，进入原版 libignition，打印 hello from launchd.1。当前退出链：Preboot role0x10不存在，ignition返回2；随后 dyld 没有 shared cache，缺失 /usr/lib/libSystem.B.dylib，PID1退出。不能把这一状态描述为完整系统启动。

用户明确批准启用 SystemOS 挂载与缓存启动。v39 启用既有 CONFIG_XNU_OWNER_CACHE_MOUNT、CACHE_STARTUP、BOOT_MANIFEST、CACHE_CARRIER，仅这四个实际配置发生变化。复用既有签名卷解析实现接入 legacy NativeUfs；增加指定 UUID 的真实策略 SHA384 查询，拒绝失效媒体迭代器。OS 与 SystemOS 的实际只读挂载、设备号、卷 UUID、签名以及缓存目录归属均需验证，拒绝时仍中止。owner boot manifest明确使用 VerifiedRoot.OwnerBootSet.v1 独立域，不伪造 Apple 身份。

现有内核 SystemOS 路径将已验签 SystemOS 挂载到 /private/preboot，并在 OS/SystemOS 均授权后配置缓存目录与对应 dyld 启动模式；缓存载体检查仍限定两个指定 UUID、只读 APFS、实际目录父节点。新增 OWNERCACHE39 记录挂载阶段、状态、只读、设备和根复核结果。

根路径、真实镜像读取、媒体发布与错误身份拒绝测试通过。最终镜像核对实际编译选项、解析/摘要/挂载符号、签名策略、公钥、原始存储 ABI 和根 UUID。两份原始信任缓存保持 v38 内容；与 v38 比较 EFI 中只改变内核。输出 boot-ufs-systemos-v39.tar，SHA256 3cc79dab6ffd2a93cb7f1f97d4d89abcedcd03fb48f22a6fc5a3fe45d1c9ddd6。仅AP，不重刷userdata。实际 SystemOS 挂载和 launchd 后续进展待设备日志确认。
