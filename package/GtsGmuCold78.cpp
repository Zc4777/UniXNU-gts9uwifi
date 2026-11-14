// SPDX-License-Identifier: BSD-2-Clause-Patent
// v78: release CM3 reset and start the staged Samsung GMU firmware through the
// already-linked ShengGmu cold-start state machine. The v77 staging path has
// already proved the canonical firmware, SMMU context, clocks, payload aliases
// and full 16,838,656-byte shared-memory readback. This file adds the first
// firmware execution step; it does not power GX, submit GPU work or touch the
// production GPU service.
#include <IOKit/IODeviceMemory.h>
#include <IOKit/IOLib.h>
#include <console/serial_protos.h>
#include <libkern/crypto/sha2.h>
#include <mach/mach_time.h>
#include "ShengGmu.h"
#include "NativeAdrenoGmuContext.h"
#include "GtsGmuValidated76.h"

extern "C" const AdrenoHfiStartupConfig *gts_gmu_startup_config74(void);
extern "C" const GtsGmuValidated76 *gts_gmu_validated76(void);
extern "C" IOReturn NativeAdrenoGmuContextPayloads(NativeAdrenoGmuPayload out[5]);
extern "C" ShengGmuStatus ShengGmuColdStart(ShengGmuDevice *,const ShengGmuConfig *,
    const AdrenoHfiStartupConfig *,const ShengGmuStartupLimits *,ShengGmuStartupResult *);
extern "C" ShengGmuStatus ShengGmuBindMmio(ShengGmuMmio *,ShengGmuIo *);

namespace {
constexpr uint64_t kColdPhys78[5] = {0x03d6a000,0x03d50000,0x0b280000,0x03d00000,0x03d9e000};
constexpr uint32_t kColdBytes78[5] = {0x35000,0x10000,0x10000,0x40000,0x1000};
constexpr uint32_t kSysReset78 = 0x1f800 * 4 - 0x6a000;
constexpr uint32_t kHfiStatus78 = 0x1f980 * 4 - 0x6a000;
constexpr uint32_t kRscBusy78 = 0x101 * 4;
constexpr uint32_t kTcmRet78 = 0x39 * 4;
constexpr uint32_t kAoClr78 = 0x23b04 * 4 - 0x6a000;
constexpr uint32_t kAoMask78 = 0x23b06 * 4 - 0x6a000;
constexpr uint32_t kAoFatal78 = (1u << 0) | (1u << 3) | (1u << 5); // WDOG_BITE, FENCE_ERR, HOST_AHB_BUS_ERROR

IOMemoryMap *gColdMaps78[5];
IOMemoryMap *gPayloadMaps78[5];
ShengGmuMmio gColdMmio78;
ShengGmuConfig gColdConfig78;
ShengGmuDevice gColdDevice78;
ShengGmuStartupResult gColdResult78;
volatile int gColdEnabled78;
bool gColdAttempted78;

uint32_t coldRead78(unsigned window,uint32_t offset) {
    return *reinterpret_cast<volatile uint32_t *>(gColdMmio78.windows[window].cpu + offset);
}
void coldState78(const char *tag) {
    kprintf("GTSCOLD78 %s reset=%x retention=%x rsc=%x hfi=%x\n",tag,
            coldRead78(0,kSysReset78),coldRead78(4,kTcmRet78),
            coldRead78(1,kRscBusy78),coldRead78(0,kHfiStatus78));
}
bool coldMapWindow78(unsigned window) {
    if (gColdMaps78[window]) return true;
    IODeviceMemory *memory = IODeviceMemory::withRange(kColdPhys78[window],kColdBytes78[window]);
    if (!memory) return false;
    gColdMaps78[window] = memory->map(kIOMapAnywhere | kIOMapInhibitCache);
    OSSafeReleaseNULL(memory);
    if (!gColdMaps78[window]) return false;
    gColdMmio78.windows[window] = {
        reinterpret_cast<volatile unsigned char *>(gColdMaps78[window]->getVirtualAddress()),
        kColdPhys78[window],kColdBytes78[window]};
    return true;
}
bool coldMapPayload78(unsigned index,const NativeAdrenoGmuPayload &payload,ShengGmuMemory *memory) {
    IODeviceMemory *descriptor = IODeviceMemory::withRange(payload.physical,payload.bytes);
    if (!descriptor) return false;
    gPayloadMaps78[index] = descriptor->map(kIOMapAnywhere | kIOMapWriteCombineCache);
    OSSafeReleaseNULL(descriptor);
    if (!gPayloadMaps78[index]) return false;
    memory->cpu = reinterpret_cast<volatile uint32_t *>(gPayloadMaps78[index]->getVirtualAddress());
    memory->bytes = static_cast<size_t>(payload.bytes);
    memory->iova = payload.iova;
    return true;
}
int coldSha78(void *,const void *data,size_t bytes,uint8_t digest[32]) {
    if (!data || !bytes || !digest) return 1;
    SHA256_CTX context;
    SHA256_Init(&context);
    SHA256_Update(&context,data,bytes);
    SHA256_Final(digest,&context);
    return 0;
}
int coldNow78(void *,uint64_t *microseconds) {
    uint64_t nanoseconds = 0;
    absolutetime_to_nanoseconds(mach_absolute_time(),&nanoseconds);
    *microseconds = nanoseconds / 1000;
    return 0;
}
int coldWait78(void *,unsigned microseconds) {IODelay(microseconds);return 0;}
} // namespace

extern "C" void gts_gmu_cold_enable78(void) {gColdEnabled78 = 1;}

extern "C" int gts_gmu_cold_start78(void) {
    if (!gColdEnabled78 || gColdAttempted78) return -1;
    gColdAttempted78 = true;
    const GtsGmuValidated76 *firmware = gts_gmu_validated76();
    const AdrenoHfiStartupConfig *startup = gts_gmu_startup_config74();
    if (!firmware || !startup || !firmware->firmware || firmware->bytes != 66844) {
        kprintf("GTSCOLD78 refused=missing-validated-input firmware=%u startup=%u\n",
                firmware != nullptr,startup != nullptr);
        return -2;
    }
    NativeAdrenoGmuPayload payloads[5];
    const IOReturn payloadStatus = NativeAdrenoGmuContextPayloads(payloads);
    if (payloadStatus) {
        kprintf("GTSCOLD78 refused=payloads status=%x\n",static_cast<unsigned>(payloadStatus));
        return -3;
    }
    for (unsigned window = 0; window < 5; ++window) {
        if (!coldMapWindow78(window)) {
            kprintf("GTSCOLD78 refused=map-window window=%u\n",window);
            return -4;
        }
    }
    gColdDevice78 = {};
    if (ShengGmuBindMmio(&gColdMmio78,&gColdDevice78.io) != ShengGmuSuccess) {
        kprintf("GTSCOLD78 refused=bind-mmio\n");
        return -5;
    }
    ShengGmuMemory *memory[5] = {&gColdConfig78.icache,&gColdConfig78.dummy,&gColdConfig78.debug,
                                 &gColdConfig78.log,&gColdConfig78.hfi};
    for (unsigned index = 0; index < 5; ++index) {
        if (!coldMapPayload78(index,payloads[index],memory[index])) {
            kprintf("GTSCOLD78 refused=map-payload index=%u\n",index);
            return -6;
        }
    }
    gColdConfig78.chip_id = 0x43050a01;
    gColdConfig78.firmware = firmware->firmware;
    gColdConfig78.firmware_bytes = firmware->bytes;
    gColdConfig78.poll_budget = 200;
    gColdDevice78.services = {nullptr,coldSha78,coldNow78,coldWait78};
    // a6xx_gmu_resume, before a6xx_gmu_fw_start: clear every AO interrupt and
    // unmask only the fatal sources. The same sequence the probe uses.
    gColdDevice78.io.write32(gColdDevice78.io.cookie,ShengGmuCore,kAoClr78,~0u);
    gColdDevice78.io.write32(gColdDevice78.io.cookie,ShengGmuCore,kAoMask78,~kAoFatal78);
    gColdDevice78.io.barrier(gColdDevice78.io.cookie);
    coldState78("before");
    kprintf("GTSCOLD78 begin windows=5 payloads=5 firmware-bytes=%llu blocks=%llu\n",
            static_cast<unsigned long long>(firmware->bytes),
            static_cast<unsigned long long>(firmware->count));
    const ShengGmuStartupLimits limits = {1000,100,50000,2000000};
    const ShengGmuStatus status = ShengGmuColdStart(&gColdDevice78,&gColdConfig78,startup,&limits,&gColdResult78);
    const ShengGmuResult &load = gColdResult78.load;
    const AdrenoHfiStartupResult &protocol = gColdResult78.protocol;
    kprintf("GTSCOLD78 status=%u phase=%u hash=%u reset=%u fw-init=%x hfi=%x ready=%u/%u ao=%x cm3=%x\n",
            static_cast<unsigned>(status),load.phase,load.complete_hash_verified,load.reset_verified,
            load.firmware_init_result,load.hfi_status,load.firmware_ready_observed,load.hfi_ready_observed,
            load.ao_fault_status,load.cm3_fault_status);
    kprintf("GTSCOLD78 protocol=%u stage=%u ack=%x fw-error=%x transport=%u commands=%u elapsed-us=%llu\n",
            static_cast<unsigned>(gColdResult78.protocol_status),static_cast<unsigned>(protocol.stage),
            protocol.acknowledged_stages,protocol.firmware_error,static_cast<unsigned>(protocol.transport_status),
            protocol.published_commands,static_cast<unsigned long long>(protocol.elapsed_us));
    coldState78("after");
    return status == ShengGmuSuccess ? 0 : -7;
}
