// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <IOKit/IODeviceMemory.h>
#include <IOKit/IOLib.h>
#include <console/serial_protos.h>
#include "GtsGmuStage75.h"
static GtsGmuCpuPayload75 gtsCpu75[5];
static GtsGmuStageResult75 gtsStaged75;
static IOMemoryMap *gtsFaultMap75;
static bool gtsAttempted75;
struct GtsSharedState75 {void *cookie;int (*stopped)(void *);};
static int gtsSharedStopped75(void *cookie){
 auto state=static_cast<GtsSharedState75 *>(cookie);
 if(state->stopped(state->cookie))return -1;
 auto fault=reinterpret_cast<volatile const uint32_t *>(gtsFaultMap75->getVirtualAddress());
 __asm__ volatile("dsb sy":::"memory");uint32_t fsr=fault[0x58/4];__asm__ volatile("dsb sy":::"memory");
 if(fsr){kprintf("GTSSHARED75 stopped=context-fault fsr=%x\n",fsr);return -1;}return 0;
}
static int gtsSharedBarrier75(void *){__asm__ volatile("dsb sy":::"memory");return 0;}
static void gtsSharedProgress75(void *,unsigned phase){kprintf("GTSSHARED75 phase=%u\n",phase);}
extern "C" void gts_gmu_shared_prepare75(void *cookie,int (*stopped)(void *)){
 if(gtsAttempted75 || !stopped)return;gtsAttempted75=true;
 IOReturn status=gts_gmu_cpu_payloads75(gtsCpu75);
 kprintf("GTSSHARED75 views-status=%x required-policy=normal-nc verified-wc=%u\n",status,status==kIOReturnSuccess);if(status)return;
 // ID1=0x40000016: 32 4K global pages, then context bank 1 at 0x21000. Read-only fault observation.
 IODeviceMemory *memory=IODeviceMemory::withRange(0x3da0000+0x21000,0x1000);
 gtsFaultMap75=memory?memory->map(kIOMapAnywhere|kIOMapInhibitCache|kIOMapReadOnly):nullptr;OSSafeReleaseNULL(memory);
 if(!gtsFaultMap75){kprintf("GTSSHARED75 stopped=fault-map\n");return;}
 GtsSharedState75 state={cookie,stopped};GtsGmuStageIo75 io={&state,gtsSharedStopped75,gtsSharedBarrier75,gtsSharedProgress75};
 unsigned stageStatus=gtsStage75(gtsCpu75,gtsGmuFirmware74,sizeof(gtsGmuFirmware74),&io,&gtsStaged75);
 GtsGmuCpuPayload75 verified[5]={};IOReturn cacheStatus=gts_gmu_cpu_payloads75(verified);
 kprintf("GTSSHARED75 status=%u phase=%u memory-changed=%u copied=%llu checked=%llu verified=%u cache-status=%x coherent-ready=%u reset-release=0 firmware-started=0 acceleration=0\n",stageStatus,gtsStaged75.phase,gtsStaged75.memory_changed,gtsStaged75.copied_bytes,gtsStaged75.checked_bytes,gtsStaged75.verified,cacheStatus,!stageStatus && !cacheStatus);
 // Every allocation, its WC page attributes and all SMMU storage remain owned on every outcome.
}
