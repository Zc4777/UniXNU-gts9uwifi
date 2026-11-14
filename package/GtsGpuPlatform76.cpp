// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <IOKit/IODeviceMemory.h>
#include <IOKit/IOLib.h>
#include <kern/thread.h>
#include <pexpert/pexpert.h>
#include <console/serial_protos.h>
#include "GtsGpuClocks71.h"
#include "GtsGmuFault75Source.h"
extern volatile uint32_t native_legacy_transfer_calls;
extern "C" void gts_gmu_resources73(void);
extern "C" void gts_gmu_startup_prepare74(void);
extern "C" void gts_gmu_shared_prepare77(void *,int (*)(void *));
extern "C" void gts_gmu_context72(unsigned,unsigned,uint32_t,uint32_t,uint32_t);
struct GgMap76 {IOMemoryMap *map[GGC70_WINDOWS];volatile uint32_t *va[GGC70_WINDOWS];unsigned lastReadWindow;};
static const uint64_t ggPa76[]={0x171000,0x3d90000,0x3da0000,0x152000,0x3d6a000,0x3d50000,0x3d9e000};
static const uint32_t ggBytes76[]={0x1000,0xa000,0x1000,0x1000,0x35000,0x10000,0x1000};
static bool ggMapWindow76(GgMap76 *s,unsigned w){
 if(s->map[w])return true;
 IODeviceMemory *memory=IODeviceMemory::withRange(ggPa76[w],ggBytes76[w]);
 // GMU core, RSCC and CX_MISC are read-only; there is no reset-release or firmware path here.
 unsigned options=kIOMapAnywhere|kIOMapInhibitCache;if(w>=GGC70_GMU)options|=kIOMapReadOnly;
 s->map[w]=memory?memory->map(options):nullptr;OSSafeReleaseNULL(memory);
 if(!s->map[w]){kprintf("GTSGPU76 mapping-failed window=%u\n",w);return false;}
 s->va[w]=reinterpret_cast<volatile uint32_t *>(s->map[w]->getVirtualAddress());return true;
}
static int ggReadMmio76(void *cookie,unsigned w,uint32_t o,uint32_t *v){
 GgMap76 *s=static_cast<GgMap76 *>(cookie);
 if(w>=GGC70_WINDOWS || o%4 || o>ggBytes76[w]-4 || !s->va[w])return -1;
 if(s->lastReadWindow!=w){kprintf("GTSGPU76 enter-window=%u pa=%llx offset=%x\n",w,ggPa76[w],o);s->lastReadWindow=w;}
 __asm__ volatile("dsb sy" ::: "memory");*v=s->va[w][o/4];__asm__ volatile("dsb sy" ::: "memory");return 0;
}
static int ggWriteMmio76(void *cookie,unsigned w,uint32_t o,uint32_t v){
 GgMap76 *s=static_cast<GgMap76 *>(cookie);
 if(w>=GGC70_WINDOWS || !s->va[w] || !ggcWriteAllowed71(w,o))return -1;
 kprintf("GTSGPU76 write-window=%u offset=%x value=%x\n",w,o,v);
 s->va[w][o/4]=v;__asm__ volatile("dsb sy" ::: "memory");return 0;
}
static void ggDelay76(void *,unsigned us){IODelay(us);}
static bool ggInspectGmu76(GgMap76 *s,const GgcResult71 *clocks){
 if(!clocks->ready || clocks->error)return false;
 for(unsigned w=GGC70_GMU;w<GGC70_WINDOWS;++w)if(!ggMapWindow76(s,w))return false;
 uint32_t reset=0,retention=0,busy=0,hfi=0;
 // a6xx_gmu.xml: core registers are GPU dword offsets minus the 0x6a000 base.
 if(ggReadMmio76(s,GGC70_GMU,0x1f800*4-0x6a000,&reset) || ggReadMmio76(s,GGC70_MISC,0x39*4,&retention) ||
  ggReadMmio76(s,GGC70_RSCC,0x101*4,&busy) || ggReadMmio76(s,GGC70_GMU,0x1f980*4-0x6a000,&hfi)){
  kprintf("GTSGPU76 gmu-state read-error=1\n");return false;}
 kprintf("GTSGPU76 gmu-state reset=%x retention=%x rsc-busy=%x hfi=%x firmware-started=0 acceleration=0\n",reset,retention,busy,hfi);
 return reset==1 && !retention && !busy && !hfi;
}
static int ggSharedStopped76(void *cookie){
 auto s=static_cast<GgMap76 *>(cookie);uint32_t reset,hfi,busy,ret,ao,cm3,gfsr,smr,s2cr;
 if(ggReadMmio76(s,GGC70_GMU,0x1f800*4-0x6a000,&reset) || ggReadMmio76(s,GGC70_GMU,0x1f980*4-0x6a000,&hfi) ||
  ggReadMmio76(s,GGC70_RSCC,0x101*4,&busy) || ggReadMmio76(s,GGC70_MISC,0x39*4,&ret) ||
  ggReadMmio76(s,GGC70_GMU,REG_GMU_AO_HOST_INTERRUPT_STATUS*4-0x6a000,&ao) ||
  ggReadMmio76(s,GGC70_GMU,REG_GMU_GMU2HOST_INTR_INFO*4-0x6a000,&cm3) ||
  ggReadMmio76(s,GG68_SMMU,0x48,&gfsr) || ggReadMmio76(s,GG68_SMMU,0x808,&smr) || ggReadMmio76(s,GG68_SMMU,0xc08,&s2cr))return -1;
 bool valid=reset==1 && !hfi && !busy && !ret && !(ao&SHENG_GMU_AO_FATAL_MASK) && !(cm3&SHENG_GMU_CM3_FATAL_MASK) && !gfsr && smr==0x80000005 && s2cr==1;
 kprintf("GTSGPU76 shared-guard valid=%u reset=%x hfi=%x rsc=%x retention=%x ao=%x cm3=%x gfsr=%x smr=%x s2cr=%x\n",valid,reset,hfi,busy,ret,ao,cm3,gfsr,smr,s2cr);
 return valid?0:-1;
}
static volatile uint32_t gtsGpuWorkerFinished145;
extern "C" bool gts_gpu_worker_finished145(void){return __atomic_load_n(&gtsGpuWorkerFinished145,__ATOMIC_ACQUIRE)!=0;}
static void ggThread76(void *,wait_result_t){
 unsigned stage=0;PE_parse_boot_argn("gts-gpu-stage",&stage,sizeof(stage));
 kprintf("GTSSTART145 early-GPU=1 first-frame-dependency=0 delay-ms=0\n");
 GgMap76 s={};s.lastReadWindow=~0u;bool ready=true;
 kprintf("GTSGPU76 begin stage=%u cpu-present-retained=1\n",stage);
 for(unsigned w=0;w<GG68_WINDOWS;++w)if(!ggMapWindow76(&s,w)){ready=false;break;}
 if(ready){GgIo68 io={&s,ggReadMmio76,ggWriteMmio76,ggDelay76};GgResult68 r;ggRun68(&io,stage,&r);
  kprintf("GTSGPU76 base error=%d complete=%u writes=%u step=%u cx-ready=%u smmu-ready=%u\n",r.error,r.complete,r.writes,r.step,r.cxReady,r.smmuReady);
  kprintf("GTSGPU76 smmu scr0=%x id0=%x id1=%x id2=%x gfsr=%x streams=%u gmu-clock=%x\n",r.scr0,r.id0,r.id1,r.id2,r.gfsr,r.streams,r.ccGmu);
  if(stage==3 && !r.error && r.smmuReady){
   bool mapped=true;for(unsigned w=GGC70_VOTE;w<GGC70_WINDOWS;++w)if(!ggMapWindow76(&s,w)){mapped=false;break;}
   if(mapped){GgcResult71 c;ggcRun71(&io,&r,&c);
   kprintf("GTSGPU76 clocks error=%u step=%u ready=%u writes=%u lock-polls=%u hub-polls=%u gmu-polls=%u\n",c.error,c.step,c.ready,c.writes,c.lockPolls,c.hubPolls,c.gmuPolls);
   kprintf("GTSGPU76 sources vote-before=%x after=%x pll-before=%x mode=%x op=%x l=%x alpha=%x hub-before=%x after=%x gmu-before=%x after=%x\n",c.voteBefore,c.voteAfter,c.pllBefore,c.pllMode,c.pllOp,c.pllL,c.pllAlpha,c.hubBefore,c.hubCfg,c.gmuBefore,c.gmuCfg);
   kprintf("GTSGPU76 branches gmu-before=%x after=%x ahb=%x cxo=%x hub=%x demet=%x axi=%x memnoc=%x\n",c.gmuClockBefore,c.gmu,c.ahb,c.cxo,c.hub,c.demet,c.axi,c.memnoc);
   kprintf("GTSGPU76 preflight observed=%u reset=%x hfi=%x rsc-busy=%x retention=%x\n",c.stateObserved,c.resetBefore,c.hfiBefore,c.busyBefore,c.retentionBefore);
   kprintf("GTSGPU76 pll-config=%x expected=20485699\n",c.pllConfig);
   bool idle72=ggInspectGmu76(&s,&c);
   if(c.ready && !c.error && !(r.gx&0x80000000u)){gts_gmu_context72(idle72,r.streams,r.id0,r.id1,r.id2);gts_gmu_resources73();gts_gmu_startup_prepare74();gts_gmu_shared_prepare77(&s,ggSharedStopped76);}
   }
  }
 }
 for(unsigned w=0;w<GGC70_WINDOWS;++w)OSSafeReleaseNULL(s.map[w]);__atomic_store_n(&gtsGpuWorkerFinished145,1,__ATOMIC_RELEASE);thread_terminate(current_thread());
}
extern "C" void gts_gpu_start76(void){
 unsigned stage=0;PE_parse_boot_argn("gts-gpu-stage",&stage,sizeof(stage));if(stage<1 || stage>3)return;
 thread_t thread=THREAD_NULL;kern_return_t rc=kernel_thread_start(ggThread76,nullptr,&thread);
 if(!rc)thread_deallocate(thread);else __atomic_store_n(&gtsGpuWorkerFinished145,1,__ATOMIC_RELEASE);kprintf("GTSGPU76 thread=%x stage=%u\n",rc,stage);
}
