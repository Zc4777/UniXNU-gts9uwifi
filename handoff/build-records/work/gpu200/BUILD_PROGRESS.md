# v200 continuation notes

User wants complete upstream GPU sync, then Samsung adaptation, build and deliver immediately. No independent post-build tests. Do not open/unplug COM4. Existing collector PID 7868 owns it.

Sources isolated at `/home/zc4777/unixnu-work/tools/gts-upstream200`; source commits in `upstream-sources.json`. Full native A740 54b41b8 + current Metal 73d582f + v199 latest 23-patch Turnip, CPU d90e457, Gop b0d812d and relevant dependencies. Active build overrides in `work/build200.py`. DarwinBoot snapshot only; original UEFI retained and external GPU RAM pool not registered.

Current command session 55084 runs `fix-dcvs200.py && build200.py && compact200.py && pack200.py`. Standalone complete GPU and display drivers had compiled successfully, but first final kernel link lacked `_native_gpu_dcvs`. The fix exports real applied GPU level from existing Samsung governor; also full busy mask and counter-reset rebasing. Watch `work/gpu200/kernel/build.log` for only new compile/link errors. `build200.py` stdout only appears at completion. Expected final `outputs/boot-wifi-driver-v200.tar` and F drive out copy.

Runtime source generation: `work/stage-runtime200.py`. Writes `GtsGpuRuntime200.cpp`: complete reference hardware init and real reset/restart; IRQ 332; ring 1; preemption mode 2; CP table switching 2; timestamp fences; restart hook to full upstream hangcheck/replay. Invoked after old Samsung bootstrap render checks fence 23 and before enabling ordinary user clients. Releases publisher lock before registering restart hook to avoid deadlock. `ioError200` reset at each hardware restart. Primary ring callbacks use direct runtime IO without repeated bootstrap cache/GMU validation.

Compatibility transform `work/gts-runtime200.py` copied to board scripts: 11 shared buffers WC; old bootstrap BR framing remains until 23; full upstream BR/BV path afterward; iOS17 GPU role fallback via task policy; absent optional pool-pager close SPI uses non-reusing fallback. Full upstream external pool implementation compiled, native allocator remains used. `OriginalAcceleratorABI.h` defines NATIVE_ACCELERATOR_BASE IOAcceleratorES. Board WiFi warnings-only cleanup: unused arena retention pointer, gLock marked maybe_unused.

`userspace200.py` succeeded. Fresh GPU parent path `addons200`, system bundle name unchanged. Restores upstream Metal flow=7 (unset override) and Turnip default concurrent binning (unset TU_DEBUG), keeps single-sample and caller-thread compile matching latest official frontend. Recompiled/re-signed plugin, preserves latest bridge194/Turnip199 signed libs and 18 boot/20 merged files. New trust entry and kernel bundle-source patch in series.

Addon bytes 13779672, SHA256 `0905265420f0b8b8e54cf891c13f613787fff25bed2464f94d70517ce1d7dcdb`; allocation unchanged from 199, boot offset 13580288, FAT offset 12089344, clusters11125..24581, ramdisk start1490944. Header compiled hash/offset updated by userspace script. Boot SHA-validated UFS reload preserved. Kernel offset25869312, FAT84MiB, boot96MiB remain required.

Do not rerun `adapt-build200.py` blindly: it rewrites build source list and drops runtime entry until stage-runtime runs. `stage-base200.py` can overwrite customized pack scripts. `stage-runtime200.py` regenerates selected board files from backups, intentionally. Current runtime and ABI fixes included; DCVS fix separate. Full source backups in before200.

Deliver firmware and concise scope, only AP/preserve userdata. Detailed user-readable scope in `outputs/v200-上游同步说明.md`. Do not claim hardware success, lower heat, full global-app enablement, external RAM pool, new UEFI or CPU DVFS. Those are not verified/implemented in this version.
