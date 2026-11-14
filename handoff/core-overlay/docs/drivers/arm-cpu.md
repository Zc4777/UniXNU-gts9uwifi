# ArmCpu

Start with the [adaptation procedure](/porting/platform) for board inputs, source changes, build integration and verification order.

ARM64 CPU, GIC and timer driver. Publishes the CPUs, interrupt controller and architectural timer.

| Repository | Maintainer | Scope |
| --- | --- | --- |
| [ArmCpu](https://github.com/UniXNU/ArmCpu) | [UniXNU](https://github.com/UniXNU) | ARM64 CPU, GIC and timer driver. Publishes the CPUs, interrupt controller and architectural timer. |

## State

The catalog targets ARM GICv3 and the ARM generic timer with the selected XNU ABI.

## Build

The selected kernel recipe builds `build/armcpu/libArmCpu.a` through `component:ArmCpu`. Enable its kernel configuration and verify the GIC/timer/PSCI resources using the platform adaptation procedure.


## Local gts9uwifi startup experiment (2026-11-10)

v44 hardware initialized9GiB and reportedCPU1 online, then stopped during concurrent secondary startup. This worktree preconfigures shared SPI-IPI distributor fields on BSP, publishes all registered secondary nubs through an atomic ready mask, and runs one BSP-bound sequential starter with bounded post-return waits and per-core SMP45 diagnostics. The actual gate passes ASan/UBSan concurrent-producer tests; kernel/prelink and package checks pass. v45 hardware success and the precise cause of the v44 hang remain unverified. Existing PSCI, GIC and XNU ABI are retained. Official16040839 was compared read-only; its renamed smp arguments are not silently substituted for this pinned revision's sheng-smp arguments.


## Local v46 startup readiness experiment

v45 hardware reached initCPU step7/PSCI0 on CPU1 and2 and stopped after startingCPU3. v46 additionally gates next-core startup on both per-core IPI and timer ISR receipt, with one empty IPI probe and bounded post-return waits. Adds kernel preparation/cache/driver stages and PSCI call-return markers; keeps control and return semantics. Predicate failure cases and kernel/package checks pass; the actual stall cause and hardware cure remain unproven. Separate3E isolation fallback does not replace the8-core goal.


gts9uwifi v160 enables all eight ADT cores (3 E + 5 P) and adopts the official sheng __ARM_AMP__/Edge defaults and idle-P stealing policy. Final packed ARM64 tests verify bucket preference, early registration fallback and heterogenous/homogeneous edge matrices; packaging preserves the working FAT geometry. The last hardware boot v158 only enabled three E cores. Eight-core PSCI startup, per-core timer/IPI and stability remain unverified pending flash. Existing BSP-bound sequential start and IRQ-ready gate are retained; boot-only processor_startup markers cover the previous first-P stall.
