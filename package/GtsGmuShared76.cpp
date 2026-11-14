// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <IOKit/IODeviceMemory.h>
#include <IOKit/IOLib.h>
#include <console/serial_protos.h>
#include "GtsGmuStage76.h"
static GtsGmuCpuPayload75 gtsCpu76[5];
static GtsGmuStageResult76 gtsStaged76;
static IOMemoryMap *gtsFaultMap76;
static bool gtsAttempted76;
struct GtsSharedState76 {void *cookie;int (*stopped)(void *);};
static int gtsSharedStopped76(void *cookie){
 auto state=static_cast<GtsSharedState76 *>(cookie);
 if(state->stopped(state->cookie))return -1;
 auto fault=reinterpret_cast<volatile const uint32_t *>(gtsFaultMap76->getVirtualAddress());
 __asm__ volatile("dsb sy":::"memory");uint32_t fsr=fault[0x58/4];__asm__ volatile("dsb sy":::"memory");
 if(fsr){kprintf("GTSSHARED76 stopped=context-fault fsr=%x\n",fsr);return -1;}return 0;
}
static int gtsSharedBarrier76(void *){__asm__ volatile("dsb sy":::"memory");return 0;}
static void gtsSharedProgress76(void *,unsigned phase){kprintf("GTSSHARED76 phase=%u\n",phase);}
extern "C" void gts_gmu_shared_prepare76(void *cookie,int (*stopped)(void *)){
 if(gtsAttempted76 || !stopped)return;gtsAttempted76=true;
 const auto validated=gts_gmu_validated76();
 if(!validated){kprintf("GTSSHARED76 refused=canonical-firmware-not-validated\n");return;}
 kprintf("GTSSHARED76 source=canonical-validated firmware-bytes=%llu blocks=%llu\n",(uint64_t)validated->bytes,(uint64_t)validated->count);
 IOReturn status=gts_gmu_cpu_payloads75(gtsCpu76);
 kprintf("GTSSHARED76 views-status=%x required-policy=normal-nc verified-wc=%u\n",status,status==kIOReturnSuccess);if(status)return;
 // ID1=0x40000016: 32 4K global pages, then context bank 1 at 0x21000. Read-only fault observation.
 IODeviceMemory *memory=IODeviceMemory::withRange(0x3da0000+0x21000,0x1000);
 gtsFaultMap76=memory?memory->map(kIOMapAnywhere|kIOMapInhibitCache|kIOMapReadOnly):nullptr;OSSafeReleaseNULL(memory);
 if(!gtsFaultMap76){kprintf("GTSSHARED76 stopped=fault-map\n");return;}
 GtsSharedState76 state={cookie,stopped};GtsGmuStageIo76 io={&state,gtsSharedStopped76,gtsSharedBarrier76,gtsSharedProgress76};
 unsigned stageStatus=gtsStage76(gtsCpu76,validated,&io,&gtsStaged76);
 GtsGmuCpuPayload75 verified[5]={};IOReturn cacheStatus=gts_gmu_cpu_payloads75(verified);
 kprintf("GTSSHARED76 status=%u phase=%u memory-changed=%u copied=%llu checked=%llu verified=%u cache-status=%x coherent-ready=%u reset-release=0 firmware-started=0 acceleration=0\n",stageStatus,gtsStaged76.phase,gtsStaged76.memory_changed,gtsStaged76.copied_bytes,gtsStaged76.checked_bytes,gtsStaged76.verified,cacheStatus,!stageStatus && !cacheStatus);
 // Every allocation, its WC page attributes and all SMMU storage remain owned on every outcome.
}
