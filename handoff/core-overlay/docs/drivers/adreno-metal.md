# AdrenoMetal

Start with the [adaptation procedure](/porting/gpu) for board inputs, source changes, build integration and verification order.

AdrenoMetal provides the Metal frontend through metal2vulkan and Turnip. It
publishes a device through `MTLAddDevice`, translates AIR, and submits work to
the kernel GPU interface.

| Field | Value |
| --- | --- |
| Repository | [UniXNU/AdrenoMetal](https://github.com/UniXNU/AdrenoMetal) |
| Implementation | A740/SM8550 graphics stack and the selected OS ABI |
| Dependencies | Adreno740, Turnip, metal2vulkan, IOGPUFamily and IOSurface interfaces |
| Board inputs | Firmware, power policy, memory layout, display integration |
| Verified device | sheng |
| Runtime plugin | `NativeAdrenoMetal` |

sheng runs the GPU-composited desktop. Exported pipeline caches are reused across
boots. The render server primes every Metal library of the OS image while the
desktop is idle: the payload carries the list (`NativeAdrenoMetal.primelist`) and
a copy of the cryptex QuartzCore library, which the render server's sandbox
cannot reach. The idle desktop submits about 6 command buffers per 250 ms at
120 Hz, so priming waits only above 8. The PR log row shows its progress; all
162 libraries are primed on sheng. With the list present the render server does
not scan directories, and each library is read only while the display is quiet.
The lists, the pipeline pack and the resume rules are in [Warm the shader caches](/porting/gpu#shader-warmup).

A render pass that cannot be encoded still returns an encoder, and its command
buffer is refused: RenderBox caches encoder methods and cannot take nil. The first problem of each process is written to the driver's
per-process text line from the thread that hit it.

```sh
python3 scripts/build-turnip-darwin.py --target ios
python3 scripts/build-adreno-metal-plugin.py
```

See [Adreno740](/drivers/adreno740) for the runtime path, staging commands, and checks.


Local gts9uwifi v146 corrects the actual145 AMFI refusal: MH_BUNDLE had an empty XML/DER entitlements blob. Remove the old signature and sign with no entitlements input. Strict verification requires slots5/7 absent and validates every code page;old-empty and damaged-page controls fail. File-backed sections are unchanged. Kernel145 and all other userspace are byte-identical;only addon plugin bytes and its owner trust hash change. AMFI remains enabled. Hardware loading/device creation/desktop rendering remain pending.


Local gts9uwifi v147 moves plugin entry logging ahead of super init,process filtering and IOKit export resolution,and adds +load identification and exact early-refusal reasons. Existing owner monitor uses NSBundle preflight/load errors and principal-class reporting without creating a GPU device or drawing. v146 signature refusal disappeared,but no backboardd entry was observed;root cause still unknown. Kernel/rendering/permissions unchanged,bundle remains without XML/DER entitlements. Monitor load success does not establish backboardd authorization. Hardware logs required.


Local gts9uwifi v148 aligns the iOS17 plugin layout with the official build: the exact v122-qualified bridge archive is linked statically, and unchanged Turnip executable code travels inside the bundle with no XML/DER library entitlements. The plugin has only original system dylib dependencies and resolves Turnip beside its own image. Internal FAT grows84 to88MiB to fit the runtime;boot96MiB,pad24MiB,kernel,UEFI andDTB remain. Final signatures,tamper rejection,FAT/AP roundtrip and actual ARM64 trust-loader checks pass. Root monitor load is not backboardd sandbox proof;hardware entry/rendering is pending and the system-client scope remains backboardd only. No all-process acceleration is claimed.


Local gts9uwifi v149 restores the proven v147 84MiB FAT/96MiB boot/24MiB pad and original packaging pipeline after the owner reported v148 UEFI Boot returned Not Found. The bridge uses v147's unchanged dynamic library;only bundle-local Turnip placement and its no-entitlement dylib signature are retained. Kernel,UEFI,DTB,config,ADT,scratch,BPB and kernel FAT offset match v147. Actual firmware PE inspection shows a64MiB addon read limit,excluding an imagined8MiB limit. Exact failed firmware path has not been captured. Host verification is not hardware boot proof;v147 remains recovery. System GPU scope still backboardd only.


Local gts9uwifi v150 changes only the owner monitor after real v149 boot success was captured. Canonical Metal discovery now precedes manual NSBundle loading;the monitor remains refused before native GPU creation. Official OSLogStore system access with exact logging grants records bounded filtered plugin/Metal loader failures. Kernel,plugin,Turnip and the hardware-booted84MiB payload layout remain. The load root cause and UI GPU are still unresolved. Host COM capture now survives blocked status replacement and stale temporary files;PID62288 captures serial-gpu-live150.


Local gts9uwifi v151 removes the unsupported iOS17 OSLogStore scope0 request and unused logging grants. Exact original ARM64 proves scope0 returns nil without writing NSError. Bounded native traces now record GPU matching/property results and owned plugin/library open,mmap and library-validation results for backboardd and the monitor. Original MAC checks,results and protections remain source-equivalent after removing observation calls. Production helper53 ASan/UBSan cases,4 original scope cases,native startup6 paths,execution MAC9 paths and final trust loading pass. Kernel and monitor change;GPU userspace and84MiB boot layout remain. Actual backboardd failure and UI GPU are still unresolved.


Local gts9uwifi v152 repairs the v151-confirmed backboardd bridge mmap EPERM path. The unchanged bridge code and initialized data now load from the plugin bundle using @loader_path, executable file mode and a signed dylib without entitlement slots. The plugin adopts the official plain framebuffer and IOSurface settings. Existing v151 Data supplies the identical Turnip, avoiding payload growth;actual ARM64 installer tests preserve that unlisted file. Kernel and84MiB boot layout remain byte-compatible with v151. Backboardd mapping and GPU rendering still require hardware confirmation.


On gts9uwifi v152, backboardd mapped the bundled bridge and entered the plugin. Device creation returned nil before the serial trace showed Turnip mapping. v153 tries the render server and Darwin cache directories, uses the runtime cache-miss fallback, and logs initialization failures. ARM64 package, installer and trust-cache checks pass. Device creation and GPU compositing await v153 hardware results.

gts9uwifi v157 sets 2× logical display scaling and gives Preferences and iconservicesagent independent Metal clients. Scanout remains owned by backboardd. Package verification passed. App content and logical scaling await hardware testing.


gts9uwifi v161 adopts upstream AdrenoMetal f72c5d6729's sysmem,nocb BGRA workaround without replacing the resident Mesa runtime. The board stops forcing whole-buffer maintenance for system WC BOs only after rechecking that every owned DRAM page is non-cacheable; any cacheable page or distrust retains maintenance. IB head diagnostics become opt-in with gpu-audit=1. Packed ARM64 policy and regressions pass. Hardware v160 confirms all eight CPUs and timer/IPI; colour and latency after v161 remain untested.
