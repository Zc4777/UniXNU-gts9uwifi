// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <IOKit/IODeviceMemory.h>
#include <IOKit/IOLib.h>
#include <kern/thread.h>
#include <pexpert/pexpert.h>
#include <console/serial_protos.h>
#include "GtsGpuClocks71.h"
extern volatile uint32_t native_legacy_transfer_calls;
extern "C" void gts_gmu_context72(unsigned,unsigned,uint32_t,uint32_t,uint32_t);
struct GgMap72 {IOMemoryMap *map[GGC70_WINDOWS];volatile uint32_t *va[GGC70_WINDOWS];unsigned lastReadWindow;};
static const uint64_t ggPa72[]={0x171000,0x3d90000,0x3da0000,0x152000,0x3d6a000,0x3d50000,0x3d9e000};
static const uint32_t ggBytes72[]={0x1000,0xa000,0x1000,0x1000,0x35000,0x10000,0x1000};
static bool ggMapWindow72(GgMap72 *s,unsigned w){
 if(s->map[w])return true;
 IODeviceMemory *memory=IODeviceMemory::withRange(ggPa72[w],ggBytes72[w]);
 // GMU core, RSCC and CX_MISC are read-only; there is no reset-release or firmware path here.
 unsigned options=kIOMapAnywhere|kIOMapInhibitCache;if(w>=GGC70_GMU)options|=kIOMapReadOnly;
 s->map[w]=memory?memory->map(options):nullptr;OSSafeReleaseNULL(memory);
 if(!s->map[w]){kprintf("GTSGPU72 mapping-failed window=%u\n",w);return false;}
 s->va[w]=reinterpret_cast<volatile uint32_t *>(s->map[w]->getVirtualAddress());return true;
}
static int ggReadMmio72(void *cookie,unsigned w,uint32_t o,uint32_t *v){
 GgMap72 *s=static_cast<GgMap72 *>(cookie);
 if(w>=GGC70_WINDOWS || o%4 || o>ggBytes72[w]-4 || !s->va[w])return -1;
 if(s->lastReadWindow!=w){kprintf("GTSGPU72 enter-window=%u pa=%llx offset=%x\n",w,ggPa72[w],o);s->lastReadWindow=w;}
 __asm__ volatile("dsb sy" ::: "memory");*v=s->va[w][o/4];__asm__ volatile("dsb sy" ::: "memory");return 0;
}
static int ggWriteMmio72(void *cookie,unsigned w,uint32_t o,uint32_t v){
 GgMap72 *s=static_cast<GgMap72 *>(cookie);
 if(w>=GGC70_WINDOWS || !s->va[w] || !ggcWriteAllowed71(w,o))return -1;
 kprintf("GTSGPU72 write-window=%u offset=%x value=%x\n",w,o,v);
 s->va[w][o/4]=v;__asm__ volatile("dsb sy" ::: "memory");return 0;
}
static void ggDelay72(void *,unsigned us){IODelay(us);}
static bool ggInspectGmu72(GgMap72 *s,const GgcResult71 *clocks){
 if(!clocks->ready || clocks->error)return false;
 for(unsigned w=GGC70_GMU;w<GGC70_WINDOWS;++w)if(!ggMapWindow72(s,w))return false;
 uint32_t reset=0,retention=0,busy=0,hfi=0;
 // a6xx_gmu.xml: core registers are GPU dword offsets minus the 0x6a000 base.
 if(ggReadMmio72(s,GGC70_GMU,0x1f800*4-0x6a000,&reset) || ggReadMmio72(s,GGC70_MISC,0x39*4,&retention) ||
  ggReadMmio72(s,GGC70_RSCC,0x101*4,&busy) || ggReadMmio72(s,GGC70_GMU,0x1f980*4-0x6a000,&hfi)){
  kprintf("GTSGPU72 gmu-state read-error=1\n");return false;}
 kprintf("GTSGPU72 gmu-state reset=%x retention=%x rsc-busy=%x hfi=%x firmware-started=0 acceleration=0\n",reset,retention,busy,hfi);
 return reset==1 && !retention && !busy && !hfi;
}
static void ggThread72(void *,wait_result_t){
 unsigned stage=0;PE_parse_boot_argn("gts-gpu-stage",&stage,sizeof(stage));
 unsigned waits=0;while(!native_legacy_transfer_calls && waits++<2400)IOSleep(100);
 if(!native_legacy_transfer_calls){kprintf("GTSGPU72 stopped=no-display-frame\n");thread_terminate(current_thread());return;}
 IOSleep(15000);GgMap72 s={};s.lastReadWindow=~0u;bool ready=true;
 kprintf("GTSGPU72 begin stage=%u cpu-present-retained=1\n",stage);
 for(unsigned w=0;w<GG68_WINDOWS;++w)if(!ggMapWindow72(&s,w)){ready=false;break;}
 if(ready){GgIo68 io={&s,ggReadMmio72,ggWriteMmio72,ggDelay72};GgResult68 r;ggRun68(&io,stage,&r);
  kprintf("GTSGPU72 base error=%d complete=%u writes=%u step=%u cx-ready=%u smmu-ready=%u\n",r.error,r.complete,r.writes,r.step,r.cxReady,r.smmuReady);
  kprintf("GTSGPU72 smmu scr0=%x id0=%x id1=%x id2=%x gfsr=%x streams=%u gmu-clock=%x\n",r.scr0,r.id0,r.id1,r.id2,r.gfsr,r.streams,r.ccGmu);
  if(stage==3 && !r.error && r.smmuReady){
   bool mapped=true;for(unsigned w=GGC70_VOTE;w<GGC70_WINDOWS;++w)if(!ggMapWindow72(&s,w)){mapped=false;break;}
   if(mapped){GgcResult71 c;ggcRun71(&io,&r,&c);
   kprintf("GTSGPU72 clocks error=%u step=%u ready=%u writes=%u lock-polls=%u hub-polls=%u gmu-polls=%u\n",c.error,c.step,c.ready,c.writes,c.lockPolls,c.hubPolls,c.gmuPolls);
   kprintf("GTSGPU72 sources vote-before=%x after=%x pll-before=%x mode=%x op=%x l=%x alpha=%x hub-before=%x after=%x gmu-before=%x after=%x\n",c.voteBefore,c.voteAfter,c.pllBefore,c.pllMode,c.pllOp,c.pllL,c.pllAlpha,c.hubBefore,c.hubCfg,c.gmuBefore,c.gmuCfg);
   kprintf("GTSGPU72 branches gmu-before=%x after=%x ahb=%x cxo=%x hub=%x demet=%x axi=%x memnoc=%x\n",c.gmuClockBefore,c.gmu,c.ahb,c.cxo,c.hub,c.demet,c.axi,c.memnoc);
   kprintf("GTSGPU72 preflight observed=%u reset=%x hfi=%x rsc-busy=%x retention=%x\n",c.stateObserved,c.resetBefore,c.hfiBefore,c.busyBefore,c.retentionBefore);
   kprintf("GTSGPU72 pll-config=%x expected=20485699\n",c.pllConfig);
   bool idle72=ggInspectGmu72(&s,&c);
   if(c.ready && !c.error && !(r.gx&0x80000000u))gts_gmu_context72(idle72,r.streams,r.id0,r.id1,r.id2);
   }
  }
 }
 for(unsigned w=0;w<GGC70_WINDOWS;++w)OSSafeReleaseNULL(s.map[w]);thread_terminate(current_thread());
}
extern "C" void gts_gpu_start72(void){
 unsigned stage=0;PE_parse_boot_argn("gts-gpu-stage",&stage,sizeof(stage));if(stage<1 || stage>3)return;
 thread_t thread=THREAD_NULL;kern_return_t rc=kernel_thread_start(ggThread72,nullptr,&thread);
 if(!rc)thread_deallocate(thread);kprintf("GTSGPU72 thread=%x stage=%u\n",rc,stage);
}
