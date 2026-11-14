// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <IOKit/IOLib.h>
#include <console/serial_protos.h>
#include "GtsGmuGx84.h"
#include "GtsGpuOperatingPoint163.h"
#include "GtsGpuDcvs164.h"
#include <IOKit/IOLib.h>
#include <kern/thread.h>
#include <pexpert/pexpert.h>
extern "C" const AdrenoHfiStartupConfig *gts_gmu_startup_config83(void);
extern "C" void gts_gpu_prepare87(ShengGmuDevice *);
static bool gtsGxAttempted84;
static ShengGmuDevice *dcvsDevice;
static unsigned dcvsInitialLevel;
static uint32_t touchReports;
extern "C" {
extern volatile uint64_t native_adreno_submit_us[8];
extern volatile uint64_t native_adreno_cache_stats[5],native_adreno_reassert_ticks;
extern volatile uint32_t native_adreno_bo_memory[8],native_adreno_import_memory[4];
}
static void gpuPhases203()
{
    static uint64_t last[8],cacheTicks,cacheBytes,reassertTicks;
    uint64_t current[8],delta[8];
    for(unsigned i=0;i<8;++i){current[i]=native_adreno_submit_us[i];delta[i]=current[i]-last[i];last[i]=current[i];}
    const uint64_t ticks=native_adreno_cache_stats[0],bytes=native_adreno_cache_stats[1],reassert=native_adreno_reassert_ticks;
    uint64_t cacheNs=0,reassertNs=0;
    absolutetime_to_nanoseconds(ticks-cacheTicks,&cacheNs);
    absolutetime_to_nanoseconds(reassert-reassertTicks,&reassertNs);
    const uint64_t count=delta[0];
    kprintf("GTSGPU203 window submits=%llu cpu-us=%llu validate=%llu reassert=%llu publish=%llu log=%llu ring=%llu cache-us=%llu cache-MiB=%llu page-attr-us=%llu owned-MiB=%u import-KiB=%u\n",
        (unsigned long long)count,(unsigned long long)(count?delta[6]/count:0),
        (unsigned long long)(count?delta[1]/count:0),(unsigned long long)(count?delta[2]/count:0),
        (unsigned long long)(count?delta[3]/count:0),(unsigned long long)(count?delta[4]/count:0),
        (unsigned long long)(count?delta[5]/count:0),(unsigned long long)(cacheNs/1000),
        (unsigned long long)((bytes-cacheBytes)>>20),(unsigned long long)(reassertNs/1000),
        native_adreno_bo_memory[4],native_adreno_import_memory[1]);
    cacheTicks=ticks;cacheBytes=bytes;reassertTicks=reassert;
}
// Upstream submission traces read the current, successfully applied GPU level.
// Preserve the upstream status layout; the existing Samsung HFI owner votes.
extern "C" {volatile uint32_t native_gpu_dcvs[15];}

extern "C" void gts_gpu_dcvs_touch164(void)
{
    __atomic_fetch_add(&touchReports, 1u, __ATOMIC_RELAXED);
}

namespace {
constexpr size_t gmuReg(unsigned reg) { return reg * 4 - 0x6a000; }
constexpr size_t BusyMask = gmuReg(0x23b0e);
constexpr size_t CounterControl = gmuReg(0x1f840);
constexpr size_t CounterSelect = gmuReg(0x1f841);
constexpr size_t CounterLow = gmuReg(0x1f844);
constexpr size_t CounterHigh = gmuReg(0x1f845);
constexpr size_t RingRead = 0x806 * 4;
constexpr size_t RingWrite = 0x807 * 4;


// GPU_CX_BUSY_MASK excludes the set bits; this differs from the RBBM GPU
// busy selector. Masking all 32 bits makes the XO power counter count no work.
bool configureBusy201(ShengGmuDevice *device)
{
    if(!device)return false;
    auto &io=device->io;uint32_t selector=0;
    return !io.read32(io.cookie,ShengGmuCore,CounterSelect,&selector) &&
        !io.write32(io.cookie,ShengGmuCore,BusyMask,0xff000000u) &&
        !io.write32(io.cookie,ShengGmuCore,CounterSelect,(selector&~0xffu)|(1u<<5)) &&
        !io.write32(io.cookie,ShengGmuCore,CounterControl,1) && !io.barrier(io.cookie);
}

bool readBusy(ShengGmuIo &io, uint64_t &ticks)
{
    uint32_t high, low, highAfter;
    for (unsigned tries = 0; tries < 3; ++tries) {
        if (io.read32(io.cookie, ShengGmuCore, CounterHigh, &high) ||
            io.read32(io.cookie, ShengGmuCore, CounterLow, &low) ||
            io.read32(io.cookie, ShengGmuCore, CounterHigh, &highAfter))
            return false;
        if (high == highAfter) {
            ticks = (uint64_t(high) << 32) | low;
            return true;
        }
    }
    return false;
}

bool healthy(ShengGmuDevice *device)
{
    uint32_t gx;
    return device && !device->poisoned && !device->hfi.poisoned &&
        !gtsGxHealth84(device) &&
        !device->io.read32(device->io.cookie, ShengGmuCore, GTSGX84_POWER, &gx) &&
        !(gx & 3);
}

bool vote(ShengGmuDevice *device, unsigned level, unsigned &bandwidth)
{
    if (device->hfi.pending_header || ShengGmuPerfVote(level, &bandwidth) != level)
        return false;
    const uint32_t request[] = {1, level, bandwidth};
    uint32_t reply[16], error = 0;
    size_t count = 0;
    // There is one post-startup HFI owner. A failed or timed-out exchange
    // stops the governor and retains the HFI transport's fault semantics.
    return AdrenoHfiExchange(&device->hfi, 30, request, 3, 500,
        [](void *) -> int { IODelay(100); return 0; },
        reply, 16, &count, &error) == AdrenoHfiSuccess && !error;
}

void runDcvs(void *context, wait_result_t)
{
    auto *device = static_cast<ShengGmuDevice *>(context);
    auto &io = device->io;
    unsigned current = dcvsInitialLevel;
    uint64_t previousBusy = 0, previousUs = 0;
    const char *failure = "counter-setup";
    GtsGpuDcvs::Policy policy{};
    uint32_t touches = __atomic_load_n(&touchReports, __ATOMIC_RELAXED);
    unsigned transitions = 0;
    uint64_t windowUs=0,windowBusy=0,levelUs[8]={};

    if (!healthy(device) ||
        !configureBusy201(device) || !readBusy(io, previousBusy) ||
        device->services.now_us(device->services.cookie, &previousUs))
        goto stopped;

    native_gpu_dcvs[0]=1;native_gpu_dcvs[1]=current;
    policy.lastWorkUs = previousUs;
    kprintf("GTSDCVS164 active=1 period-ms=16 level=%u floor=%u top=%u\n",
        current, GtsGpuDcvs::Floor, GtsGpuDcvs::Top);
    for (;;) {
        IOSleep(16);
        uint64_t ticks, nowUs;
        uint32_t read, write;
        failure = "sample";
        if (!healthy(device) || !readBusy(io, ticks) ||
            device->services.now_us(device->services.cookie, &nowUs) ||
            io.read32(io.cookie, ShengGmuGpu, RingRead, &read) ||
            io.read32(io.cookie, ShengGmuGpu, RingWrite, &write))
            break;
        if (nowUs < previousUs)
            break;
        // A successful upstream GPU reset reinitializes its counters. Rebase
        // this measurement instead of leaving the GPU at its pre-hang level.
        if(ticks<previousBusy){previousBusy=ticks;previousUs=nowUs;continue;}
        const uint64_t elapsed = nowUs - previousUs;
        const uint64_t delta = ticks - previousBusy;
        previousUs = nowUs;
        previousBusy = ticks;
        if (!elapsed || elapsed > 1000000)
            continue;
        const uint64_t busyUs = delta > elapsed * 20 ? elapsed : delta * 5 / 96;
        windowUs+=elapsed;windowBusy+=busyUs;
        if(current>=1 && current<=8)levelUs[current-1]+=elapsed;
        if(windowUs>=10000000){
            native_gpu_dcvs[4]=uint32_t(windowBusy*100/windowUs);
            uint32_t mask=0,select=0,control=0;
            io.read32(io.cookie,ShengGmuCore,BusyMask,&mask);
            io.read32(io.cookie,ShengGmuCore,CounterSelect,&select);
            io.read32(io.cookie,ShengGmuCore,CounterControl,&control);
            kprintf("GTSDCVS201 sample level=%u mhz=%u busy-pct=%u busy-us=%llu window-us=%llu ticks=%llu mask=%x select=%x control=%x\n",
                current,GtsGpuDcvs::MHz[current],native_gpu_dcvs[4],
                (unsigned long long)windowBusy,(unsigned long long)windowUs,
                (unsigned long long)ticks,mask,select,control);
            for(unsigned i=0;i<8;++i){native_gpu_dcvs[5+i]=uint32_t(levelUs[i]*100/windowUs);levelUs[i]=0;}
            gpuPhases203();
            windowUs=windowBusy=0;
        }
        const uint32_t nextTouches = __atomic_load_n(&touchReports, __ATOMIC_RELAXED);
        const auto next = GtsGpuDcvs::sample(policy, current, nowUs, elapsed,
            busyUs, read != write, touches != nextTouches);
        touches = nextTouches;
        if (next.level == current)
            continue;

        unsigned bandwidth = 0;
        failure = "hfi-vote";
        if (!vote(device, next.level, bandwidth)) {
            native_gpu_dcvs[3]=native_gpu_dcvs[3]+1;
            break;
        }
        if (++transitions <= 20 || transitions % 120 == 0)
            kprintf("GTSDCVS164 vote=%u from=%u level=%u mhz=%u bw=%u reason=%u busy-us=%llu window-us=%llu\n",
                transitions, current, next.level, GtsGpuDcvs::MHz[next.level], bandwidth,
                unsigned(next.reason), (unsigned long long)busyUs, (unsigned long long)elapsed);
        GtsGpuDcvs::accepted(policy, current, next.level);
        current = next.level;
        native_gpu_dcvs[1]=current;native_gpu_dcvs[2]=native_gpu_dcvs[2]+1;
        if(unsigned(next.reason)==5)native_gpu_dcvs[13]=native_gpu_dcvs[13]+1;
        if(unsigned(next.reason)==6)native_gpu_dcvs[14]=native_gpu_dcvs[14]+1;
    }

stopped:
    native_gpu_dcvs[0]=0;
    kprintf("GTSDCVS164 stopped stage=%s level=%u hfi-poisoned=%u pending=%x\n",
        failure, current, unsigned(device->hfi.poisoned), device->hfi.pending_header);
    thread_terminate(current_thread());
}
}

extern "C" bool gts_gpu_dcvs_rearm201(ShengGmuDevice *device)
{
    const bool ready=configureBusy201(device);
    kprintf("GTSDCVS201 counter-ready=%u mask=ff000000\n",unsigned(ready));
    return ready;
}

extern "C" void gts_gpu_dcvs_start164(void)
{
    unsigned enabled = 1;
    PE_parse_boot_argn("gpu-dcvs", &enabled, sizeof(enabled));
    if (!enabled || !dcvsDevice)
        return;

    const auto *config = gts_gmu_startup_config83();
    for (unsigned level = GtsGpuDcvs::Floor; level <= GtsGpuDcvs::Top; ++level) {
        unsigned bandwidth = 0;
        if (!config || level >= config->gpu_count ||
            config->gpu[level].hz != uint64_t(GtsGpuDcvs::MHz[level]) * 1000000 ||
            ShengGmuPerfVote(level, &bandwidth) != level ||
            !bandwidth || bandwidth >= config->bandwidth_count) {
            kprintf("GTSDCVS164 refused=stock-opp-table level=%u\n", level);
            return;
        }
    }
    thread_t thread;
    const auto status = kernel_thread_start(runDcvs, dcvsDevice, &thread);
    if (status == KERN_SUCCESS)
        thread_deallocate(thread);
    else
        kprintf("GTSDCVS164 refused=thread status=%d\n", status);
}

static GtsGmuGxResult84 gtsGxResult84;
extern "C" void gts_gmu_gx_start84(ShengGmuDevice *device){
 if(gtsGxAttempted84)return;gtsGxAttempted84=true;
 GtsGpuOperatingPoint163 point{};
 if (!gtsGpuOperatingPoint163(gts_gmu_startup_config83(), &point)) {
  kprintf("GTSGX84 refused=board-policy\n");
  return;
 }
 kprintf("GTSOPP163 requested-hz=%llu perf=%u bandwidth=%u\n",
     (unsigned long long)point.hz, point.perf, point.bandwidth);
 unsigned status = gtsGxStart84(device, point, &gtsGxResult84);
 const auto &r=gtsGxResult84;
 kprintf("GTSGX84 status=%u phase=%u transport=%u fw-error=%x published=%u oob=%u ack=%u gx-ready=%u gx=%x/%x info=%x/%x polls=%u poisoned=%u reset-verified=%u rbbm=%x gbif=%x acceleration=0\n",status,r.phase,r.transport,r.firmware_error,r.published,r.oob_attempted,r.ack_observed,r.gx_ready,r.gx_before,r.gx_after,r.oob_before,r.oob_after,r.polls,r.poisoned,r.reset_verified,r.rbbm,r.gbif);
 if (!status && r.gx_ready && !r.poisoned) {
  dcvsDevice = device;
  dcvsInitialLevel = point.perf;native_gpu_dcvs[1]=point.perf;
  gts_gpu_prepare87(device);
 }
 // No CP, ZAP or work submission. Retain OOB/GMU/queues/maps on success; no replay on failure.
}
