// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <IOKit/IODeviceMemory.h>
#include <IOKit/IOLib.h>
#include <console/serial_protos.h>
#include <mach/mach_time.h>
#include "GtsRpmhVote81.h"
#include "GtsRpmhPolicy81Source.h"
#include "ShengGmuVotes.h"
extern "C" int gts_gmu_rail_addresses80(uint32_t *,uint32_t *);
extern "C" const ShengGmuVoteInputs *gts_gmu_resources_inputs73(void);
extern "C" void gts_gmu_bandwidth83(void);
static IOMemoryMap *gtsRpmhMap81;
static GtsRpmhVoteResult81 gtsRpmhResult81;
static bool gtsRpmhAttempted81;
static int read81(void *,uint32_t o,uint32_t *v){if(!v || o%4 || o>0xfffc || !gtsRpmhMap81)return -1;auto p=reinterpret_cast<volatile const uint32_t *>(gtsRpmhMap81->getVirtualAddress());__asm__ volatile("dsb sy":::"memory");*v=p[o/4];__asm__ volatile("dsb sy":::"memory");return 0;}
static int write81(void *,uint32_t o,uint32_t v){if(!gtsRpmhMap81 || !gtsRpmhVoteAllowed81(o))return -1;auto p=reinterpret_cast<volatile uint32_t *>(gtsRpmhMap81->getVirtualAddress());p[o/4]=v;__asm__ volatile("dsb sy":::"memory");return 0;}
static int barrier81(void *){__asm__ volatile("dsb sy":::"memory");return 0;}
static int now81(void *,uint64_t *v){uint64_t ns=0;absolutetime_to_nanoseconds(mach_absolute_time(),&ns);*v=ns/1000;return 0;}
static int wait81(void *,unsigned us){IODelay(us);return 0;}
static unsigned corner81(const ShengGmuAux &a,unsigned level){if(!a.data || !a.bytes || a.bytes%2 || a.bytes>32)return 0;for(unsigned i=0;i<a.bytes/2;++i)if((a.data[2*i]|unsigned(a.data[2*i+1])<<8)>=level)return i;return 0;}
extern "C" void gts_rpmh_vote81(void){
 if(gtsRpmhAttempted81)return;gtsRpmhAttempted81=true;
 uint32_t mx,cx;auto inputs=gts_gmu_resources_inputs73();if(!inputs || gts_gmu_rail_addresses80(&mx,&cx)){kprintf("GTSPOWER82 refused=missing-input\n");return;}
 GtsRpmhRequest80 req[2]={{mx,corner81(inputs->mx,GTS_MX_BOOT_LEVEL81)},{cx,corner81(inputs->cx,GTS_CX_BOOT_LEVEL81)}};
 if(req[0].corner!=7 || req[1].corner!=7){kprintf("GTSPOWER82 refused=unexpected-stock-corners mx=%u cx=%u\n",req[0].corner,req[1].corner);return;}
 IODeviceMemory *m=IODeviceMemory::withRange(0x17a20000,0x10000);gtsRpmhMap81=m?m->map(kIOMapAnywhere|kIOMapInhibitCache):nullptr;OSSafeReleaseNULL(m);if(!gtsRpmhMap81){kprintf("GTSPOWER82 refused=mapping\n");return;}
 // Preserve any larger recorded HLOS request across every retained command slot, including disabled history.
 for(unsigned t=0;t<7;++t)for(unsigned c=0;c<16;++c){uint32_t at=0xd00+t*672+c*24,msg,address,data;
  if(read81(nullptr,at+0x34,&msg) || read81(nullptr,at+0x38,&address) || read81(nullptr,at+0x3c,&data))return;
  for(unsigned i=0;i<2;++i)if((msg&0x10000) && address==req[i].address){if(data>9){kprintf("GTSPOWER82 refused=unknown-prior-corner\n");return;}if(data>req[i].corner)req[i].corner=data;}
 }
 kprintf("GTSPOWER82 begin stock-levels=%u/%u mx=%x/%u cx=%x/%u tcs=2 irq2=masked completion=fresh-command-status firmware-started=0\n",GTS_MX_BOOT_LEVEL81,GTS_CX_BOOT_LEVEL81,mx,req[0].corner,cx,req[1].corner);
 GtsRpmhVoteIo81 io={{nullptr,read81,write81,barrier81},now81,wait81};unsigned status=gtsRpmhVote81(&io,req,&gtsRpmhResult81);auto &r=gtsRpmhResult81;
 kprintf("GTSPOWER82 status=%u phase=%u writes=%u triggered=%u completed=%u cleaned=%u poisoned=%u polls=%u irq=%x cmd=%x/%x response=%x/%x elapsed-us=%llu firmware-started=0 acceleration=0\n",status,r.phase,r.writes,r.trigger_attempted,r.completed,r.cleaned,r.poisoned,r.polls,r.irq,r.commands[0],r.commands[1],r.response[0],r.response[1],r.elapsed);
 if(!status && r.completed && r.cleaned && !r.poisoned)gts_gmu_bandwidth83();
 // Keep the active rail votes and all mappings for this boot. No rollback-to-off, replay or GMU reset release.
}
