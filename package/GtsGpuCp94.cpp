// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <IOKit/IOLib.h>
#include <console/serial_protos.h>
#include <mach/mach_time.h>
#include "ShengGmu.h"
#include "GtsGmuGx84Source.h"
#include "GtsGpuCp94.h"
extern "C" void gts_gpu_context_fault94(void);
extern "C" void gts_gpu_copy_start95(ShengGmuDevice *,NativeAdrenoRing *,const GtsCpIo94 *,const GtsGpuView85 *,size_t);
extern "C" void gts_gpu_cp_quarantine94(ShengGmuDevice *);
struct GtsCpOwner94 {ShengGmuDevice *device;NativeAdrenoRingIo ring;NativeAdrenoRingCache cache;void *cookie;int (*health)(void *);};
static GtsCpOwner94 gtsCpOwner94;
static NativeAdrenoCpInit gtsCp94;
static GtsCpResult94 gtsCpResult94;
static bool gtsCpAttempted94;
static uint32_t gtsCpLastReg94,gtsCpLastValue94;
static int health94(void *){return !gtsCpOwner94.device || !gtsCpOwner94.health || gtsCpOwner94.health(gtsCpOwner94.cookie)?-1:0;}
static int read94(void *,uint32_t at,uint32_t *v){
 if(health94(nullptr))return -1;int s=gtsCpOwner94.ring.read32(gtsCpOwner94.ring.cookie,at,v);gtsCpLastReg94=at;if(!s)gtsCpLastValue94=*v;return s;
}
static int write94(void *,uint32_t at,uint32_t v){
 if(health94(nullptr))return -1;
 const bool allowed=(at==0x808 && v==1) || (at==0x807 && (v==17 || v==28)) ||
  (at==0x885 && (v==1 || v==2)) || ((at==0xf803 || at==0xf800 || at==0xf801 || at==0xf802) && !v) || (at==0x8e28 && (v&(1u<<11)));
 if(!allowed)return -1;
 return gtsCpOwner94.device->io.write32(gtsCpOwner94.device->io.cookie,ShengGmuGpu,size_t(at)*4,v);
}
static int barrier94(void *){__asm__ volatile("dsb sy":::"memory");return health94(nullptr);}
static int publish94(void *,const volatile uint32_t *p,size_t n){if(health94(nullptr))return -1;return gtsCpOwner94.cache.publish(gtsCpOwner94.cache.cookie,p,n);}
static int acquire94(void *,volatile uint32_t *p,size_t n){if(health94(nullptr))return -1;return gtsCpOwner94.cache.acquire(gtsCpOwner94.cache.cookie,p,n);}
static uint64_t now94(void *){uint64_t ns=0;absolutetime_to_nanoseconds(mach_absolute_time(),&ns);return ns/1000;}
static int idle94(void *){IODelay(100);return health94(nullptr);}
extern "C" unsigned gts_gpu_cp_run94(const GtsCpIo94 *io,NativeAdrenoRing *ring,NativeAdrenoCpInit *init,const GtsGpuView85 *v,size_t n,GtsCpResult94 *r){return gtsCpRun94(io,ring,init,v,n,r);}
extern "C" void gts_gpu_cp_start94(ShengGmuDevice *d,NativeAdrenoRing *ring,const NativeAdrenoRingIo *rio,const NativeAdrenoRingCache *cache,void *cookie,int (*health)(void *),const GtsGpuView85 *v,size_t n){
 if(gtsCpAttempted94)return;gtsCpAttempted94=true;if(!d || !ring || !rio || !cache || !health || !v || n!=11)return;
 gtsCpOwner94={d,*rio,*cache,cookie,health};const GtsCpIo94 io={{nullptr,write94,read94,barrier94,nullptr,nullptr},{nullptr,publish94,acquire94},nullptr,health94,now94,idle94};
 kprintf("GTSCP94 begin original-Samsung-SQE=1 CP_ME_INIT=1 scratch-iova=302000 pattern=5e9a740 poll-only=1 ZAP=0\n");
 uint64_t begin=now94(nullptr);unsigned status=gts_gpu_cp_run94(&io,ring,&gtsCp94,v,n,&gtsCpResult94);auto &r=gtsCpResult94;if(!r.elapsed){uint64_t now=now94(nullptr);if(now>=begin)r.elapsed=now-begin;}
 kprintf("GTSCP94 status=%u phase=%u native=%x init-fence=%u/%u write-fence=%u/%u scratch=%x polls=%u SQE-started=%u elapsed-us=%llu submissions=%u last-reg=%x value=%x rendering=0\n",status,r.phase,r.native,r.init_fence,r.init_seen,r.write_fence,r.write_seen,r.scratch,r.polls,r.started,r.elapsed,ring->submissions(),gtsCpLastReg94,gtsCpLastValue94);
 if(!status){gts_gpu_copy_start95(d,ring,&io,v,n);return;}
 gts_gpu_cp_quarantine94(d);
}
extern "C" void gts_gpu_cp_quarantine94(ShengGmuDevice *d){
 gts_gpu_context_fault94();uint32_t gx=3,halt=~0u;int h=-1;
 // A possible live CP retains every allocation; attempt native SQE halt3 only while GX is observed on.
 if(!d->io.read32(d->io.cookie,ShengGmuCore,GTSGX84_POWER,&gx) && !(gx&3)){
  uint32_t regs[]={0x210,0x39,0x821,0x823,0x806,0x807};
  for(auto at:regs){uint32_t value=~0u;int s=d->io.read32(d->io.cookie,ShengGmuGpu,at*4,&value);kprintf("GTSCP94 diagnostic-reg=%x value=%x status=%d\n",at,value,s);}
  h=d->io.write32(d->io.cookie,ShengGmuGpu,0x808*4,3);if(!h)h=d->io.read32(d->io.cookie,ShengGmuGpu,0x808*4,&halt);
 }
 d->poisoned=1;d->hfi.poisoned=1;uint32_t reset=~0u;int s=d->io.write32(d->io.cookie,ShengGmuCore,GTSGX84_RESET,1);if(!s)s=d->io.read32(d->io.cookie,ShengGmuCore,GTSGX84_RESET,&reset);
 kprintf("GTSCP94 retained=1 SQE-halt-verified=%u reset-verified=%u replay=0\n",!h && halt==3,!s && reset==1);
}
