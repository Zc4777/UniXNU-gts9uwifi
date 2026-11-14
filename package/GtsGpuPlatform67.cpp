// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <IOKit/IODeviceMemory.h>
#include <IOKit/IOLib.h>
#include <kern/thread.h>
#include <pexpert/pexpert.h>
#include <console/serial_protos.h>
#include "GtsGpuPower67.h"
extern volatile uint32_t native_legacy_transfer_calls;
struct GgMap67 { IOMemoryMap *map[GG67_WINDOWS]; volatile uint32_t *va[GG67_WINDOWS]; unsigned lastReadWindow; };
static const uint64_t ggPa67[]={0x00171000,0x03d90000,0x03da0000};
static const uint32_t ggBytes67[]={0x1000,0xa000,0x1000};
static int ggReadMmio67(void *cookie,unsigned w,uint32_t o,uint32_t *v){
 GgMap67 *s=static_cast<GgMap67 *>(cookie);
 if(w>=GG67_WINDOWS || o%4 || o>ggBytes67[w]-4 || !s->va[w])return -1;
 if(s->lastReadWindow!=w){kprintf("GTSGPU67 enter-window=%u pa=%llx offset=%x\n",w,ggPa67[w],o);s->lastReadWindow=w;}
 __asm__ volatile("dsb sy" ::: "memory");*v=s->va[w][o/4];__asm__ volatile("dsb sy" ::: "memory");return 0;
}
static int ggWriteMmio67(void *cookie,unsigned w,uint32_t o,uint32_t v){
 GgMap67 *s=static_cast<GgMap67 *>(cookie);
 if(w>=GG67_WINDOWS || !s->va[w] || !((w==GG67_GCC && o==4) || (w==GG67_CC && (o==0x9108 || o==0x911c || o==0x7000))))return -1;
 kprintf("GTSGPU67 write-window=%u offset=%x value=%x\n",w,o,v);
 s->va[w][o/4]=v;__asm__ volatile("dsb sy" ::: "memory");return 0;
}
static void ggDelay67(void *,unsigned us){IODelay(us);}
static void ggThread67(void *,wait_result_t){
 unsigned stage=0;PE_parse_boot_argn("gts-gpu-stage",&stage,sizeof(stage));
 unsigned waits=0;while(!native_legacy_transfer_calls && waits++<2400)IOSleep(100);
 if(!native_legacy_transfer_calls){kprintf("GTSGPU67 stopped=no-display-frame\n");thread_terminate(current_thread());return;}
 IOSleep(15000);GgMap67 s={};s.lastReadWindow=~0u;bool ready=true;
 kprintf("GTSGPU67 begin stage=%u cpu-present-retained=1\n",stage);
 for(unsigned w=0;w<GG67_WINDOWS;++w){
  IODeviceMemory *memory=IODeviceMemory::withRange(ggPa67[w],ggBytes67[w]);
  s.map[w]=memory?memory->map(kIOMapAnywhere|kIOMapInhibitCache):nullptr;OSSafeReleaseNULL(memory);
  if(!s.map[w]){ready=false;kprintf("GTSGPU67 mapping-failed window=%u\n",w);break;}
  s.va[w]=reinterpret_cast<volatile uint32_t *>(s.map[w]->getVirtualAddress());
 }
 if(ready){GgIo67 io={&s,ggReadMmio67,ggWriteMmio67,ggDelay67};GgResult67 r;ggRun67(&io,stage,&r);
  kprintf("GTSGPU67 status error=%d complete=%u writes=%u cx-ready=%u smmu-ready=%u\n",r.error,r.complete,r.writes,r.cxReady,r.smmuReady);
  kprintf("GTSGPU67 gcc ahb-before=%x after=%x cx-before=%x after=%x hw=%x gx=%x cc-ahb=%x smmu-clock=%x gmu-clock=%x\n",r.ahbBefore,r.ahbAfter,r.cxBefore,r.cxAfter,r.cxHw,r.gx,r.ccAhb,r.ccSmmu,r.ccGmu);
  kprintf("GTSGPU67 smmu scr0=%x id0=%x id1=%x id2=%x gfsr=%x streams=%u first-smr=%x first-s2cr=%x acceleration=0\n",r.scr0,r.id0,r.id1,r.id2,r.gfsr,r.streams,r.firstSmr,r.firstS2cr);
 }
 for(unsigned w=0;w<GG67_WINDOWS;++w)OSSafeReleaseNULL(s.map[w]);
 thread_terminate(current_thread());
}
extern "C" void gts_gpu_start67(void){
 unsigned stage=0;PE_parse_boot_argn("gts-gpu-stage",&stage,sizeof(stage));if(stage<1 || stage>3)return;
 thread_t thread=THREAD_NULL;kern_return_t rc=kernel_thread_start(ggThread67,nullptr,&thread);
 if(!rc)thread_deallocate(thread);kprintf("GTSGPU67 thread=%x stage=%u\n",rc,stage);
}
