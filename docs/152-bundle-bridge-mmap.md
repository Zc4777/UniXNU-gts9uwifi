

本地gts9uwifi v152修复v151实机捕获的backboardd桥接库映射EPERM路径：原运行时代码与初始化数据保持，改用插件包内@loader_path、正常执行文件模式及无权限块的动态库签名。接入官方普通帧缓冲/IOSurface设置。保留v151 Data中的相同Turnip以维持84MiB布局；实际ARM64安装流程已验证保留未列文件。v151内核保持，backboardd新映射和GPU渲染需实机确认。

v152：修复 backboardd 桥接库映射失败
包：boot-gpu-bundle-bridge-v152-3E.tar，100669440字节，仅boot.img。
SHA256：db38eec2c4f3377f3f73bb78137225f66e4e9d312d6d547eb01fb15ecb014726
Odin选AP，保留当前v151 Data，不双清，无需PREPARE；这是增量包，不能用于全新Data。可回退v151。不会自动刷机、重启或抹Data。
v151实机确认：COM4新记录serial-gpu-live151连接1，140660字节，内核与Loader151均进入；7文件安装成功无错误。backboardd PID57找到IOAcceleratorES，插件Info/本体open、mmap和库验证通过；/usr/libexec/libgts_metal_bridge.dylib的mmap两次EPERM(1)，库验证本身0；没有backboardd插件入口。CPU12次swap接受/完成，8次复制。
实际修复：把桥接库放进NativeAdrenoMetal.bundle，插件LC_LOAD_DYLIB和桥接库ID使用@loader_path/libgts_metal_bridge.dylib；文件mode0755；移除非主程序不需要的XML/DER权限块并按4KiB页签名。桥接库13个初始化段逐字节保持，153个nmb导出保持；官方前端源保持。没有放宽任何安全检查。没有断言旧EPERM究竟来自哪一个安全模块。
同步采用官方普通帧缓冲/IOSurface设置（禁用Apple专用压缩），只在backboardd初始化后应用。其他应用GPU策略仍未开放。
84MiB FAT、96MiB boot、24MiB填充、kernel簇/偏移、v151内核逐字节、UEFI/DTB/配置/ADT/scratch保持。为保留已验证的启动布局，addon仍7文件：装入新bridge，不重复装入v151已安装的Turnip。现有Turnip路径/private/var/ngpu/addons/NativeAdrenoMetal.bundle/libvulkan_freedreno.dylib、SHA256 6e507a390829a42e477b5a9954153e33f4f71ae0a0e9f272feb8ca0039eb3fd2、TC hash保持。实际ARM64安装流程在受控VFS/zlib环境中验证3路径：合法包7文件，3写4同，未列出的Turnip字节保持；错误魔数与零数量均未写入。实机仍需保留原Data。
本地检查通过：实际iOS17 bundle构建、库路径与依赖、每页签名、桥接库篡改负例、原信任模块0/2/3/4保持、owner仅换2项、实际最终ARM64信任加载、FAT/boot/tar往返。hardware_tested=false。下一轮看GTSLOAD151新bundle路径mmap=0、Plugin152 process=backboardd，再看Desktop144 device/presenter/frames；不能把此构建当作GPU已跑通。
COM4只读PID22296，work/serial-gpu-live151；此连接1是v151缓存，下一连接预计2。记录器在等待设备，旧serial-gpu-live150不再用。
工作目录/mnt/c/Users/Zc4777/Documents/Codex/2026-11-11/f-tab-s9-ultra-wifi/work/gpu-bundle-bridge-v152。
