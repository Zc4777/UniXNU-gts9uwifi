# Adreno740

A740 kernel GPU driver.

The implementation covers A740 on SM8550. GPU commands and scanout copy have been verified on sheng. Platform inputs provide firmware, power policy, and memory resources.

Build and interface details: [documentation](https://unixnu.com/drivers/adreno740). Component sources and dependencies: [catalog](https://unixnu.com/reference/components).


On gts9uwifi v153, backboardd mapped Turnip and published its first buffers before device creation returned DeviceLost. v154 applies the reference A7xx BR/BV framing to validated render-server submissions from fence 24 onward. The original diagnostic probe retains its fence window. ARM64 packet and admission tests pass. GPU completion awaits hardware confirmation.


On gts9uwifi v154, backboardd presented hundreds of GPU frames. Interactive swaps averaged about 100 ms in one 64-swap sample, with recurring device-memory errors. v155 assigns the render server a 2 GiB GPU virtual address range and samples submission time and driver errors throughout the boot. Hardware latency after the change remains to be measured.


gts9uwifi v156 groups the physical cache maintenance of a GPU memory descriptor in runs of up to 64 pages across span boundaries. Every DRAM cache line still receives the requested operation and each run ends with a synchronization barrier before preemption resumes. Hardware latency remains to be measured.


gts9uwifi v161 adopts upstream AdrenoMetal f72c5d6729's sysmem,nocb BGRA workaround without replacing the resident Mesa runtime. The board stops forcing whole-buffer maintenance for system WC BOs only after rechecking that every owned DRAM page is non-cacheable; any cacheable page or distrust retains maintenance. IB head diagnostics become opt-in with gpu-audit=1. Packed ARM64 policy and regressions pass. Hardware v160 confirms all eight CPUs and timer/IPI; colour and latency after v161 remain untested.
