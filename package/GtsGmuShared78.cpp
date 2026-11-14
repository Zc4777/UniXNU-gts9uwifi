// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <IOKit/IODeviceMemory.h>
#include <IOKit/IOLib.h>
#include <console/serial_protos.h>
#include "GtsGmuStage76.h"
#include "GtsSmmuFault77.h"
#include "GtsGmuHfi78.h"
static GtsGmuCpuPayload75 gtsCpu77[5];
static GtsGmuStageResult76 gtsStaged77;
static IOMemoryMap *gtsFaultMap77;
static bool gtsAttempted77;
extern "C" void gts_rpmh_inspect79(void);
static AdrenoHfi gtsHfi78;
static GtsGmuHfiResult78 gtsHfiResult78;
struct GtsSharedState77 {void *cookie;int (*stopped)(void *);};
static int gtsSharedStopped77(void *cookie){
 auto state=static_cast<GtsSharedState77 *>(cookie);
 if(state->stopped(state->cookie))return -1;
 auto fault=reinterpret_cast<volatile const uint32_t *>(gtsFaultMap77->getVirtualAddress());
 __asm__ volatile("dsb sy":::"memory");uint32_t fsr=fault[0x58/4];__asm__ volatile("dsb sy":::"memory");
 const uint32_t faults=gtsSmmuFaults77(fsr);
 kprintf("GTSSHARED77 context-fsr raw=%x format=%u faults=%x mask=%x\n",fsr,gtsSmmuFormat77(fsr),faults,GtsSmmuFaultMask77);
 if(faults){kprintf("GTSSHARED77 stopped=context-fault fsr=%x faults=%x\n",fsr,faults);return -1;}return 0;
}
static int gtsSharedBarrier77(void *){__asm__ volatile("dsb sy":::"memory");return 0;}
static void gtsSharedProgress77(void *,unsigned phase){kprintf("GTSSHARED77 phase=%u\n",phase);}
extern "C" void gts_gmu_shared_prepare77(void *cookie,int (*stopped)(void *)){
 if(gtsAttempted77 || !stopped)return;gtsAttempted77=true;
 const auto validated=gts_gmu_validated76();
 if(!validated){kprintf("GTSSHARED77 refused=canonical-firmware-not-validated\n");return;}
 kprintf("GTSSHARED77 source=canonical-validated firmware-bytes=%llu blocks=%llu\n",(uint64_t)validated->bytes,(uint64_t)validated->count);
 IOReturn status=gts_gmu_cpu_payloads75(gtsCpu77);
 kprintf("GTSSHARED77 views-status=%x required-policy=normal-nc verified-wc=%u\n",status,status==kIOReturnSuccess);if(status)return;
 // ID1=0x40000016: 32 4K global pages, then context bank 1 at 0x21000. Read-only fault observation.
 IODeviceMemory *memory=IODeviceMemory::withRange(0x3da0000+0x21000,0x1000);
 gtsFaultMap77=memory?memory->map(kIOMapAnywhere|kIOMapInhibitCache|kIOMapReadOnly):nullptr;OSSafeReleaseNULL(memory);
 if(!gtsFaultMap77){kprintf("GTSSHARED77 stopped=fault-map\n");return;}
 GtsSharedState77 state={cookie,stopped};GtsGmuStageIo76 io={&state,gtsSharedStopped77,gtsSharedBarrier77,gtsSharedProgress77};
 unsigned stageStatus=gtsStage76(gtsCpu77,validated,&io,&gtsStaged77);
 GtsGmuCpuPayload75 verified[5]={};IOReturn cacheStatus=gts_gmu_cpu_payloads75(verified);
 kprintf("GTSSHARED77 status=%u phase=%u memory-changed=%u copied=%llu checked=%llu verified=%u cache-status=%x coherent-ready=%u reset-release=0 firmware-started=0 acceleration=0\n",stageStatus,gtsStaged77.phase,gtsStaged77.memory_changed,gtsStaged77.copied_bytes,gtsStaged77.checked_bytes,gtsStaged77.verified,cacheStatus,!stageStatus && !cacheStatus);
 if(!stageStatus && !cacheStatus && gtsStaged77.verified){
  GtsGmuHfiIo78 hfiIo={&state,gtsSharedStopped77,gtsSharedBarrier77};
  unsigned hfiStatus=gtsHfiInitialize78(&verified[4],&hfiIo,&gtsHfi78,&gtsHfiResult78);
  GtsGmuCpuPayload75 finalViews[5]={};IOReturn finalCache=gts_gmu_cpu_payloads75(finalViews);
  if(finalCache)gtsHfi78.poisoned=1;
  kprintf("GTSHFI78 status=%u phase=%u changed=%u verified=%u cache=%x queues=3 bytes=16384 iova=%x mismatch-word=%u observed=%x expected=%x notified=0 commands=0 reset-release=0 firmware-started=0 acceleration=0\n",hfiStatus,gtsHfiResult78.phase,gtsHfiResult78.memory_changed,gtsHfiResult78.verified,finalCache,gtsHfi78.iova,gtsHfiResult78.mismatch_word,gtsHfiResult78.observed,gtsHfiResult78.expected);
  if(!hfiStatus && !finalCache && gtsHfiResult78.verified)gts_rpmh_inspect79();
 }
 // Every allocation, its WC page attributes and all SMMU storage remain owned on every outcome.
}
