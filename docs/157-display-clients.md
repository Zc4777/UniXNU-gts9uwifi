v157 界面缩放与设置 Metal
Odin AP 选择 boot-gpu-display-clients-v157-3E.tar。保留 Data，跳过 PREPARE 和双清。可以回退 v156。
SHA-256 15cfd50ea88373d4d1387ea1c0ef597f1d87938c6133a06b4b81b8989ac0813e

启动参数和 ADT /chosen 同时使用 2×，物理画面仍是 2960×1848。设置进程 Preferences 和 iconservicesagent 使用独立 Metal 设备和 GPU 地址空间。呈现连接仍由 backboardd 持有。已完成内核、插件签名、ARM64 提交、安装器、信任缓存及启动布局验证。设置内容和实际缩放需刷机确认。
从 21H461 原系统镜像确认了默认壁纸 7570 和官方 PNG 覆盖对应的两张 HEIC 素材。此包尚未部署壁纸覆盖，也未加入新的帧率优化。
