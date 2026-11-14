// SPDX-License-Identifier: BSD-2-Clause-Patent
// SM8550 PCIe0 SID0x1401; exact requester mapping from Samsung X910 FDT.
// Uses ArmSmmu4K native S1. No global SMMU reset/BYPASS or UFS mapping changes.
#include <IOKit/IOLib.h>
#include <IOKit/IODeviceMemory.h>
#include <IOKit/IOBufferMemoryDescriptor.h>
#include <console/serial_protos.h>
#include "ArmSmmu4KStreams.h"
#include "GtsWifiDma177.h"
namespace {
constexpr uint64_t Base=0x15000000,IOVA=0x10000000;
constexpr size_t Registers=0x100000,Bytes=128u<<20,TablePages=66;
IOMemoryMap *mapping;
IOBufferMemoryDescriptor *arena,*pool;
volatile uint8_t *mmio;
ArmSmmu4KConfig tablesConfig;
ArmSmmu4KResult tablesResult;
ArmSmmu4KContextConfig config;
ArmSmmu4KStreamState routes;
unsigned bank,slot,asid;size_t gr1,cb;
bool attempted,ready,leased;
uint32_t originalCr0,id0,id1,id2,oldSmr,oldS2cr;
static uint32_t read(size_t o){__asm__ volatile("dsb sy":::"memory");return *reinterpret_cast<volatile uint32_t *>(mmio+o);}
int read32(void *,size_t o,uint32_t *v){if(!v || (o&3) || o>Registers-4)return 1;*v=read(o);return 0;}
int read64(void *,size_t o,uint64_t *v){if(!v || (o&7) || o>Registers-8)return 1;__asm__ volatile("dsb sy":::"memory");*v=*reinterpret_cast<volatile uint64_t *>(mmio+o);return 0;}
bool allowed(size_t o) {
 if(!leased)return false;
 if(o==0x800+4*slot || o==0xc00+4*slot || o==gr1+4*bank || o==gr1+0x800+4*bank)return true;
 constexpr unsigned fields[]={0,0x10,0x20,0x28,0x30,0x38,0x3c,0x58,0x610,0x618,0x7f0};
 for(unsigned f:fields)if(o==cb+f)return true;
 return false;
}
int write32(void *,size_t o,uint32_t v){if((o&3) || o>Registers-4 || !allowed(o) || read(0)!=originalCr0)return 1;*reinterpret_cast<volatile uint32_t *>(mmio+o)=v;__asm__ volatile("dsb sy":::"memory");return 0;}
int write64(void *,size_t o,uint64_t v){if((o&7) || (o!=cb+0x20 && o!=cb+0x28) || !allowed(o) || read(0)!=originalCr0)return 1;*reinterpret_cast<volatile uint64_t *>(mmio+o)=v;__asm__ volatile("dsb sy":::"memory");return 0;}
int barrier(void *){__asm__ volatile("dsb sy":::"memory");return 0;}
ArmSmmu4KIo io={nullptr,Registers,read32,read64,write32,write64,barrier};
void clean(void *p,size_t n){uintptr_t a=uintptr_t(p)&~uintptr_t(63),z=(uintptr_t(p)+n+63)&~uintptr_t(63);for(;a<z;a+=64)__asm__ volatile("dc civac, %0"::"r"(a):"memory");__asm__ volatile("dsb sy":::"memory");}
// Read-only selection; reject any existing matching/masked route. There is no
// live route reassignment or reuse of another device's disabled context.
int select() {
 originalCr0=read(0);id0=read(0x20);id1=read(0x24);id2=read(0x28);
 if((originalCr0&0x407)!=0x406 || (id0&(1u<<8)) || !(id0&(1u<<27)) || read(0x48))return -2;
 unsigned slots=id0&255,banks=id1&255,s2=(id1>>16)&255;
 size_t pages=size_t(1)<<(((id1>>28)&7)+1);gr1=(id1>>31)?65536:4096;
 if(!slots || !banks || banks>128 || slots>255 || 2*pages*gr1>Registers)return -3;
 bool used[128]={};uint16_t usedAsids[256]={};slot=slots;
 for(unsigned i=0;i<slots;++i){uint32_t smr=read(0x800+4*i),s2cr=read(0xc00+4*i);
  if(smr&0x80000000u){unsigned mask=(smr>>16)&0x7fff,id=smr&0xffff;if(!((0x1401^id)&~mask&0xffff))return -4;if(!(s2cr&0x30000) && (s2cr&255)<128)used[s2cr&255]=true;}
  else if(slot==slots && !smr && ((s2cr&0x30000)==0 || (s2cr&0x30000)==0x20000)){slot=i;oldSmr=smr;oldS2cr=s2cr;}
 }
 bank=banks;
 for(unsigned i=s2;i<banks;++i){size_t b=(pages+i)*gr1;uint64_t t0=0,t1=0;if(b+0x800>Registers)return -3;read64(nullptr,b+0x20,&t0);read64(nullptr,b+0x28,&t1);usedAsids[2*i]=uint16_t(t0>>48);usedAsids[2*i+1]=uint16_t(t1>>48);
  if(bank==banks && !used[i] && !(read(b)&1) && !t0 && !t1)bank=i;
 }
 if(slot==slots || bank==banks)return -5;
 asid=256;for(;asid<65536;++asid){bool taken=false;for(unsigned i=0;i<2*banks;++i)taken|=usedAsids[i]==asid;if(!taken)break;}
 if(asid==65536)return -6;cb=(pages+bank)*gr1;
 return 0;
}
}
extern "C" int gts_wifi_dma_prepare177(GtsWifiDma177 *out) {
 if(!out || attempted)return -1;attempted=true;
 IODeviceMemory *m=IODeviceMemory::withRange(Base,Registers);mapping=m?m->map(kIOMapAnywhere|kIOMapInhibitCache):nullptr;OSSafeReleaseNULL(m);if(!mapping)return -1;
 mmio=reinterpret_cast<volatile uint8_t *>(mapping->getVirtualAddress());int rc=select();
 kprintf("GTSWIFI177 dma-select=%d cr0=%x id=%x/%x/%x slot=%u bank=%u asid=%u\n",rc,originalCr0,id0,id1,id2,slot,bank,asid);if(rc)return rc;
 IOOptionBits options=kIODirectionInOut|kIOMemoryPhysicallyContiguous|kIOMemoryMapperNone;
 arena=IOBufferMemoryDescriptor::inTaskWithOptions(kernel_task,options,Bytes,4096);
 pool=IOBufferMemoryDescriptor::inTaskWithOptions(kernel_task,options,TablePages*4096,4096);
 if(!arena || !pool)return -7;
 IOByteCount arenaSpan=0,poolSpan=0;uint64_t pa=arena->getPhysicalSegment(0,&arenaSpan,kIOMemoryMapperNone),pt=pool->getPhysicalSegment(0,&poolSpan,kIOMemoryMapperNone);
 if(arenaSpan<Bytes || poolSpan<TablePages*4096 || !pa || !pt || (pa|pt)&4095 || pa+Bytes>(1ull<<36) || pt+TablePages*4096>(1ull<<36))return -8;
 tablesConfig={32,36,pt,Bytes/4096};ArmSmmu4KRange range={IOVA,pa,Bytes,ArmSmmu4KRead|ArmSmmu4KWrite,1,3};
 auto table=static_cast<uint64_t *>(pool->getBytesNoCopy());rc=ArmSmmu4KBuild(&tablesConfig,&range,1,table,TablePages,&tablesResult);if(rc)return -10-rc;
 bzero(arena->getBytesNoCopy(),Bytes);clean(arena->getBytesNoCopy(),Bytes);clean(table,TablePages*4096);
 // Recheck the exact chosen resources immediately before the first mutation.
 if(read(0)!=originalCr0 || read(0x800+4*slot)!=oldSmr || read(0xc00+4*slot)!=oldS2cr || (read(cb)&1))return -30;
 leased=true;if(write32(nullptr,0xc00+4*slot,2u<<16) || read(0xc00+4*slot)!=(2u<<16))return -31;
 config={&tablesConfig,nullptr,&tablesResult,nullptr,id0,id2,asid,0,0,1,0};
 ArmSmmu4KStream stream={slot,0x1401};ArmSmmu4KStreamResult check={};rc=ArmSmmu4KCheckFaultedStreams(&io,&stream,1,bank,&check);if(rc)return -40-rc;
 ArmSmmu4KProgramResult program={};rc=ArmSmmu4KProgramDisabledContext(&io,bank,&config,4096,&program);
 kprintf("GTSWIFI177 dma-context=%d phase=%u enabled=%u cb=%llx fsr=%x\n",rc,program.phase,program.enabled,program.context_offset,program.fault_status);if(rc)return -60-rc;
 rc=ArmSmmu4KAttachStreams(&io,&routes,&stream,1,bank,&config,&check);if(rc)return -80-rc;
 ready=true;*out={static_cast<uint8_t *>(arena->getBytesNoCopy()),IOVA,Bytes};
 kprintf("GTSWIFI177 dma-ready=1 sid=1401 slot=%u bank=%u asid=%u iova=%llx pa=%llx bytes=%llu tables=%llu retained=1\n",slot,bank,asid,IOVA,pa,(uint64_t)Bytes,(uint64_t)tablesResult.table_pages);return 0;
}
extern "C" int gts_wifi_dma_observe177(void) {
 if(!ready)return -1;ArmSmmu4KStreamResult r={};int rc=ArmSmmu4KObserveOwnedStreams(&io,&routes,&config,&r);
 if(rc){ready=false;kprintf("GTSWIFI177 dma-fault=%d fsr=%x global=%x retained=1\n",rc,r.context.fault_status,r.global_fault);}return rc;
}
extern "C" void gts_wifi_dma_sync177(uint64_t bus,size_t n,int) {
 if(!arena || bus<IOVA || n>Bytes || bus-IOVA>Bytes-n)return;
 clean(static_cast<uint8_t *>(arena->getBytesNoCopy())+(bus-IOVA),n);
}
