gts9uwifi v153 的 backboardd 已加载 Turnip 并发布首批缓冲区，设备创建随后返回 DeviceLost。v154 从 fence 24 起对已通过校验的渲染服务提交使用参考 A7xx BR/BV 封包。原诊断探针保持原 fence 范围。ARM64 封包及提交校验通过，实机 GPU 完成仍待确认。

v154 桌面 GPU 提交封包
Odin AP 选择 boot-gpu-desktop-ring-v154-3E.tar。保留当前 Data，跳过 PREPARE 和双清。可以回退 v153。
包大小 100669440 字节。SHA-256 bcfa773edd9e9bee34dfb6fa3c9cc7afba8fc771b7aeef1dbbece3bf4829ef96。

v153 实机 COM4 连接 3，共 131921 字节。backboardd 的缓存目录可写，Turnip 通过加载与库验证。内核记录六个缓冲区发布，随后设备创建报 DeviceLost。屏幕继续走 CPU，记录八次复制。v153 的 RPC 跟踪仅限旧探针，无法确认是哪一个 RPC 首先返回错误。

板级 ring 过去只给 fence 120 到 127 使用完整 A7xx BR/BV prologue 和 31 字 fence。实际桌面 Turnip 从 fence 24 起步。v154 把完整封包用在经过验证的桌面提交上，环空间预留、线程控制与 fence 一起切换。原探针范围、启动提交和进程检查照旧。桌面 ABI 状态会写入串口，便于检查提交、等待及 GPU 状态。

最终 ARM64 模拟检查覆盖首个桌面 fence、后续编号、原探针区间和旧封包，并复测提交门禁、安装和信任缓存。AP 的 EFI payload 仅替换内核，固定启动布局已核对。平板上的实际 fence 完成和桌面 GPU 渲染仍待 v154 实机确认。
