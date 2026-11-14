// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <IOKit/IODeviceMemory.h>
#include <IOKit/IOLib.h>
#include <console/serial_protos.h>
#include "GtsRpmhInspect79.h"
#include "NativeAdrenoSha256.h"
extern "C" void gts_rpmh_stage80(void);
static IOMemoryMap *gtsRpmhMap79;
static GtsRpmhSnapshot79 gtsRpmhSnapshots79[2];
static bool gtsRpmhAttempted79;
static int gtsRpmhRead79(void *,uint32_t offset,uint32_t *value){
 if(!value || offset%4 || offset>GTS_RPMH_BYTES79-4 || !gtsRpmhMap79)return -1;
 auto base=reinterpret_cast<volatile const uint32_t *>(gtsRpmhMap79->getVirtualAddress());
 __asm__ volatile("dsb sy":::"memory");*value=base[offset/4];__asm__ volatile("dsb sy":::"memory");return 0;
}
static int gtsRpmhBarrier79(void *){__asm__ volatile("dsb sy":::"memory");return 0;}
extern "C" void gts_rpmh_inspect79(void){
 if(gtsRpmhAttempted79)return;gtsRpmhAttempted79=true;
 IODeviceMemory *memory=IODeviceMemory::withRange(GTS_RPMH_PHYSICAL79,GTS_RPMH_BYTES79);
 gtsRpmhMap79=memory?memory->map(kIOMapAnywhere|kIOMapInhibitCache|kIOMapReadOnly):nullptr;OSSafeReleaseNULL(memory);
 if(!gtsRpmhMap79){kprintf("GTSRPMH79 status=mapping-failed writes=0\n");return;}
 GtsRpmhIo79 io={nullptr,gtsRpmhRead79,gtsRpmhBarrier79};
 for(unsigned pass=0;pass<2;++pass){
  unsigned status=gtsRpmhInspect79(&io,&gtsRpmhSnapshots79[pass]);const auto &s=gtsRpmhSnapshots79[pass];
  kprintf("GTSRPMH79 pass=%u status=%u drv=2 physical=%llx id=%x version=%u.%u config=%x solver=%x max-tcs=%u ncpt=%u irq-enable=%x irq-status=%x writes=0\n",pass,status,(uint64_t)GTS_RPMH_PHYSICAL79,s.id,s.major,s.minor,s.config,s.solver,s.max_tcs,s.ncpt,s.irq_enable,s.irq_status);
  if(status)return;
 }
 const auto &s=gtsRpmhSnapshots79[1];unsigned changed=0;
 const auto a=reinterpret_cast<const uint32_t *>(&gtsRpmhSnapshots79[0]);const auto b=reinterpret_cast<const uint32_t *>(&s);
 for(size_t i=0;i<sizeof(s)/4;++i)if(a[i]!=b[i])++changed;
 for(unsigned t=0;t<7;++t){const auto &v=s.tcs[t];
  kprintf("GTSRPMH79 tcs=%u type=%s control=%x status=%x enable=%x wait=%x\n",t,t<3?"active":t<5?"sleep":"wake",v.control,v.status,v.enable,v.wait);
  for(unsigned c=0;c<s.ncpt;++c)if(v.enable&(1u<<c)){const auto &cmd=v.commands[c];kprintf("GTSRPMH79 tcs=%u cmd=%u msg=%x address=%x data=%x status=%x response=%x\n",t,c,cmd.msg,cmd.address,cmd.data,cmd.status,cmd.response);}
 }
 uint8_t digest[32];NativeAdrenoSha256::hash(reinterpret_cast<const uint8_t *>(&s),sizeof(s),digest);
 kprintf("GTSRPMH79 inspected=1 changed-words=%u snapshot-sha-prefix=%02x%02x%02x%02x power-votes-issued=0 ownership-qualified=0 firmware-started=0 acceleration=0\n",changed,digest[0],digest[1],digest[2],digest[3]);
 if(!changed && s.id==0x30000 && s.config==0x800c8104 && s.irq_enable==1 && !s.irq_status)gts_rpmh_stage80();
}
