// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <IOKit/IODeviceMemory.h>
#include <IOKit/IOLib.h>
#include <console/serial_protos.h>
#include <mach/mach_time.h>
#include "GtsRpmhBandwidth83.h"
#include "AdrenoHfiStartup.h"
#include "GtsGpuOperatingPoint163.h"
extern "C" const AdrenoHfiStartupConfig *gts_gmu_startup_config83(void);
extern "C" void gts_gmu_cold_start83(void);
static IOMemoryMap *gtsBwMap83;
static GtsRpmhBwResult83 gtsBwResult83;
static bool gtsBwAttempted83;
static int bwRead83(void *,uint32_t o,uint32_t *v){if(!v || o%4 || o>0xfffc || !gtsBwMap83)return -1;auto p=reinterpret_cast<volatile const uint32_t *>(gtsBwMap83->getVirtualAddress());__asm__ volatile("dsb sy":::"memory");*v=p[o/4];__asm__ volatile("dsb sy":::"memory");return 0;}
static int bwWrite83(void *,uint32_t o,uint32_t v){if(!gtsBwMap83 || !gtsRpmhBwAllowed83(o))return -1;auto p=reinterpret_cast<volatile uint32_t *>(gtsBwMap83->getVirtualAddress());p[o/4]=v;__asm__ volatile("dsb sy":::"memory");return 0;}
static int bwBarrier83(void *){__asm__ volatile("dsb sy":::"memory");return 0;}
static int bwNow83(void *,uint64_t *v){uint64_t ns=0;absolutetime_to_nanoseconds(mach_absolute_time(),&ns);*v=ns/1000;return 0;}
static int bwWait83(void *,unsigned us){IODelay(us);return 0;}
extern "C" void gts_gmu_bandwidth83(void){
 if(gtsBwAttempted83)return;gtsBwAttempted83=true;
 const auto c=gts_gmu_startup_config83();
 GtsGpuOperatingPoint163 point{};
 if(!gtsGpuOperatingPoint163(c,&point) || AdrenoHfiStartupValidate(c) || c->cnoc_count!=1 || c->ddr_count!=3){kprintf("GTSBW83 refused=startup-table\n");return;}
 const unsigned bw=point.bandwidth;
 GtsRpmhRequest80 req[4]={{c->cnoc_addresses[0],c->cnoc_data[1][0]},{c->ddr_addresses[0],c->ddr_data[bw][0]},{c->ddr_addresses[1],c->ddr_data[bw][1]},{c->ddr_addresses[2],c->ddr_data[bw][2]}};
 IODeviceMemory *m=IODeviceMemory::withRange(0x17a20000,0x10000);gtsBwMap83=m?m->map(kIOMapAnywhere|kIOMapInhibitCache):nullptr;OSSafeReleaseNULL(m);if(!gtsBwMap83){kprintf("GTSBW83 refused=mapping\n");return;}
 kprintf("GTSBW83 begin tcs=1 levels=%u commands=4 cn0=%x/%x sh0=%x/%x mc0=%x/%x acv=%x/%x\n",bw,req[0].address,req[0].corner,req[1].address,req[1].corner,req[2].address,req[2].corner,req[3].address,req[3].corner);
 GtsRpmhVoteIo81 io={{nullptr,bwRead83,bwWrite83,bwBarrier83},bwNow83,bwWait83};unsigned status=gtsRpmhBandwidth83(&io,req,&gtsBwResult83);auto &r=gtsBwResult83;
 kprintf("GTSBW83 status=%u phase=%u triggered=%u completed=%u cleaned=%u poisoned=%u polls=%u cmd=%x/%x/%x/%x elapsed-us=%llu\n",status,r.phase,r.trigger_attempted,r.completed,r.cleaned,r.poisoned,r.polls,r.commands[0],r.commands[1],r.commands[2],r.commands[3],r.elapsed);
 if(!status && r.completed && r.cleaned && !r.poisoned)gts_gmu_cold_start83();
}
