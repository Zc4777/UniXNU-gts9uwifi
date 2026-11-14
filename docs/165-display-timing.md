v165 显示调度和 DPU 实测

Odin AP 选择 boot-display-timing-v165.tar，保留 Data，跳过 PREPARE 和双清。可回退 v164。
SHA-256 7f75a2b33857b38b92f567df8f3297a6f78e9688f6cedc0c30eb98e2a4e8f433

v164 实机确认 GMU 接受 680 MHz 投票。一个 30 秒窗口完成 1407 次 swap，约 47 次/秒，包含操作中的停顿。软件 VSync 参数为 60，日志没有物理扫描频率。

v165 使用 UniXNU 上游的 IOMFBDisplayRefresh 路径，向合成器请求 120 Hz。日志 GTSCADENCE165 给出 swap 速率、软件事件和刷新属性发布次数。GTSTIMING165 只读三星主 DSI 的 DPU 帧计数；只有计数启用且增长时才输出有效的接口频率。此包尚待实机确认物理刷新、出帧节奏和响应。新版 GMEM Turnip 已独立编译，v165 仍使用已安装的 Turnip。
