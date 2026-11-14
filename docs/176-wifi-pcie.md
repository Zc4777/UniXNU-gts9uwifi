# v176：三星 Wi-Fi 上电与 PCIe 探测候选

基线v175，设备SM-X910，系统iPadOS17.7.11/21H461。尚未刷机实测。

Odin只刷AP：boot-wifi-pcie-v176.tar。仅含boot.img，保留userdata，不需要格式化Data。

本版已经把锁定版本Ath12kWifi的125个生产对象链接进内核，13项XNU导入全部满足，没有重复定义。芯片运行入口暂不启动；当前首先验证三星的上电与PCIe链路。

新增路径：进入桌面初始化后，工作线程等待20秒，再保持WLAN_EN/PERST低电平，确认PMK8550睡眠时钟，向现有ADSP/AOP线程提交电源任务。该任务在ADSP完成电源接管后，串行发送13条三星WLAN PDC消息，通过已有TCS1所有者配置7路WCN电源及SN7带宽，逐笔等待真实完成。没有另开一个QMP邮箱所有者，也不修改全局SMMU。之后按SM8550的时钟、PHY和复位时序训练PCIe0，读取端点ID，要求0x110717cb。

现阶段没有无线端点DMA、没有MHI固件下载、没有扫描或系统网络接口，因此设置里还不能联网。发现异常电压历史、资源缺失、邮箱/电源完成超时或PCIe链路失败时，停止后续步骤并保持无线芯片复位；超时事务不强行清除重放。

v175的充电源码及完整USB组件逐项哈希保持一致。UFS源码、旧Wi-Fi DMA开关均未改；音频路由、功放、GPU、触摸和系统原始可执行代码保持基线。ADSP文件新增受工作请求控制的共享电源任务，音频正常启动路径仍保留。

已通过：28项真实owner函数电源模型案例、5项实际PCIe探测流程案例，ASan/UBSan；全内核链接；最终包ARM64电量、音频、信任、Data安装4组回归；Ath12kWifi生产对象/导入审计和payload资源范围检查。模型不是平板实测。

刷后保持电脑线连接，不用先拔插；等进桌面后约20–60秒。我看GTSWIFI176日志中的rail、noc、power-result、stage、phy、dbg和endpoint。成功第一关应出现endpoint=110717cb。拿到这个证据后再接私有DMA、固件和21H461的网络接口。可以通过gts-wifi=0禁用本次硬件探测，但本包默认启用。

AP SHA256：c4f7c934583b26c79fbc0f44731845d83a8df309fe3d091e7a8d7db14dd9dce9
AP大小：100669440 bytes

上游锁定：Ath12kWifi 5f7f5a8a9f02f7ab45ed10a2f226e348c519a838；UniXNU-sheng 1108068537d5396edb2c63b2f8c6f5b97b0a4bbc；Ubuntu三星板级资料ab3240123ce64f9be08f5e225cd27f53835d0589。Linux依赖458c6079fc1d41d564c37679c8ace02cd83ee817，使用原组件source-lock校验。
