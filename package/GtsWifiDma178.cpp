// SPDX-License-Identifier: BSD-2-Clause-Patent
// Samsung PCIe0 owns only SID 0x1401, one unused stream slot and context.
// Uses native S1 4K translation; global policy and other devices stay intact.
#include <IOKit/IOLib.h>
#include <IOKit/IODeviceMemory.h>
#include <IOKit/IOBufferMemoryDescriptor.h>
#include <kern/task.h>
#include <vm/pmap.h>
#include <mach/vm_param.h>
#include <vm/memory_types.h>
#include <arm/memory_types.h>
#include <console/serial_protos.h>
#include "AppsSmmuLock.h"
#include "ArmSmmu4KStreams.h"
#include "GtsWifiDma178.h"
#include "GtsWifiDmaPolicy178.h"
extern "C" int armcpu_spi_attach(uint32_t,bool,void (*)(void *),void *,uint32_t *,uint64_t *) __attribute__((weak_import));
// Exact XNU vm/pmap.h ABI; some exported SDK header views hide this prototype.
extern "C" unsigned int pmap_cache_attributes(ppnum_t);
extern "C" uint64_t kvtophys(vm_offset_t);
namespace {
constexpr uint64_t Base=0x15000000,IOVA=0x10000000;
constexpr size_t Registers = 0x100000, Bytes = 128u << 20, TablePages = 66;
constexpr size_t SmmuPage = 4096, TableBytes = TablePages * SmmuPage;
constexpr uint64_t PhysicalLimit = 1ull << 36;
IOMemoryMap *mapping;IOBufferMemoryDescriptor *arena;volatile uint8_t *mmio;
ArmSmmu4KConfig tc;ArmSmmu4KResult tr;ArmSmmu4KContextConfig config;ArmSmmu4KStreamState routes;
GtsWifiLease178 lease;bool attempted,ready,leased;volatile unsigned failed;
uint32_t read(size_t o){__asm__ volatile("dsb sy":::"memory");return *reinterpret_cast<volatile uint32_t *>(mmio+o);}
uint64_t readq(size_t o){__asm__ volatile("dsb sy":::"memory");return *reinterpret_cast<volatile uint64_t *>(mmio+o);}
void raw(size_t o,uint32_t v){*reinterpret_cast<volatile uint32_t *>(mmio+o)=v;__asm__ volatile("dsb sy":::"memory");}
int r32(void *,size_t o,uint32_t *v){if(!v || (o&3) || o>Registers-4)return 1;*v=read(o);return 0;}
int r64(void *,size_t o,uint64_t *v){if(!v || (o&7) || o>Registers-8)return 1;*v=readq(o);return 0;}
int w32(void *,size_t o,uint32_t v){if(!leased || (o&3) || !gtsWifiWrite178(lease,o) || read(0)!=lease.cr0 || __atomic_load_n(&failed,__ATOMIC_ACQUIRE))return 1;raw(o,v);return 0;}
int w64(void *,size_t o,uint64_t v){if(!leased || (o&7) || !gtsWifiWrite178(lease,o,true) || read(0)!=lease.cr0 || __atomic_load_n(&failed,__ATOMIC_ACQUIRE))return 1;*reinterpret_cast<volatile uint64_t *>(mmio+o)=v;__asm__ volatile("dsb sy":::"memory");return 0;}
// The CPU view and device IOVA are contiguous. The wired backing pages need
// not be adjacent, so coalesce only the physical runs that actually are.
int buildDmaTables(IOBufferMemoryDescriptor *buffer, IOBufferMemoryDescriptor *tables) {
 const uintptr_t va = reinterpret_cast<uintptr_t>(buffer->getBytesNoCopy());
 const uintptr_t tableVa = reinterpret_cast<uintptr_t>(tables->getBytesNoCopy());
 const uint64_t tablePa = kvtophys(tableVa);
 if (!tablePa || (tablePa & (SmmuPage - 1)) || tablePa > PhysicalLimit - TableBytes) {
  kprintf("GTSWIFI185 invalid-table-pa=%llx\n", tablePa);
  return -8;
 }
 for (size_t off = 0; off < TableBytes; off += SmmuPage) {
  if (kvtophys(tableVa + off) != tablePa + off) {
   kprintf("GTSWIFI185 noncontiguous-table-offset=%llu\n", (uint64_t)off);
   return -8;
  }
 }
 constexpr size_t rangeBytes = (Bytes / SmmuPage) * sizeof(ArmSmmu4KRange);
 auto *ranges = static_cast<ArmSmmu4KRange *>(IOMallocData(rangeBytes));
 if (!ranges) return -7;
 size_t count = 0;
 int status = 0;
 for (size_t off = 0; off < Bytes; off += SmmuPage) {
  const uint64_t pa = kvtophys(va + off);
  if (!pa || (pa & (SmmuPage - 1)) || pa > PhysicalLimit - SmmuPage) {
   kprintf("GTSWIFI185 invalid-arena-pa=%llx offset=%llu\n", pa, (uint64_t)off);
   status = -8;
   break;
  }
  const unsigned attr = pmap_cache_attributes(ppnum_t(pa >> PAGE_SHIFT));
  if (attr != VM_WIMG_WCOMB) {
   kprintf("GTSWIFI185 dma-cache-refused offset=%llu attr=%x expected=%x\n",
           (uint64_t)off, attr, VM_WIMG_WCOMB);
   status = -9;
   break;
  }
  if (count && ranges[count - 1].physical + ranges[count - 1].bytes == pa) {
   ranges[count - 1].bytes += SmmuPage;
  } else {
   ranges[count++] = {IOVA + off, pa, SmmuPage, ArmSmmu4KRead | ArmSmmu4KWrite, 0, 3};
  }
 }
 if (!status) {
  tc = {32, 36, tablePa, Bytes / SmmuPage};
  const int result = ArmSmmu4KBuild(&tc, ranges, count, reinterpret_cast<uint64_t *>(tableVa), TablePages, &tr);
  kprintf("GTSWIFI185 dma-map result=%d runs=%llu pages=%llu table-pa=%llx\n",
          result, (uint64_t)count, (uint64_t)tr.leaf_pages, tablePa);
  if (result) status = -10 - result;
 }
 IOFreeData(ranges, rangeBytes);
 return status;
}
int barrier(void *){__asm__ volatile("dsb sy":::"memory");return 0;}
ArmSmmu4KIo io={nullptr,Registers,r32,r64,w32,w64,barrier};
void clean(void *p,size_t n){uintptr_t a=uintptr_t(p)&~uintptr_t(63),z=(uintptr_t(p)+n+63)&~uintptr_t(63);for(;a<z;a+=64)__asm__ volatile("dc cvac, %0"::"r"(a):"memory");__asm__ volatile("dsb sy":::"memory");}
// Fault handlers own the leased bank and the global fault-reporting IRQ.
// Preserve first fault evidence; stop the endpoint and quarantine only its SID.
// No recovery, reassignment, table freeing or global control reset follows.
void quarantine() {
 gts_wifi_quiesce178();
 if(leased && read(0)==lease.cr0){
  uint32_t m=read(0x800+4*lease.slot);
  if(m==0x80001401u || m==lease.smr)raw(0xc00+4*lease.slot,0x20000);
 }
}
void contextFault(void *) {
 uint32_t fsr=read(lease.cb+0x58);if(!(fsr&0xc00001fe))return;
 if(!__atomic_exchange_n(&failed,1u,__ATOMIC_ACQ_REL))kprintf("GTSWIFI178 context-fault bank=%u fsr=%x far=%llx syn=%x retained=1\n",lease.bank,fsr,readq(lease.cb+0x60),read(lease.cb+0x68));
 quarantine();raw(lease.cb,read(lease.cb)&~(1u<<6));raw(lease.cb+0x58,fsr&0xc00001fe);
}
void globalFault(void *) {
 uint32_t fsr=read(0x48);if(!fsr)return;
 if(!__atomic_exchange_n(&failed,1u,__ATOMIC_ACQ_REL))kprintf("GTSWIFI178 global-fault fsr=%x syn=%x/%x/%x retained=1\n",fsr,read(0x50),read(0x54),read(0x58));
 quarantine();raw(0x48,fsr); // W1C only observed status, never sCR0
}
}
extern "C" int gts_wifi_dma_prepare178(GtsWifiDma178 *out) {
 if(!out || attempted)return -1;attempted=true;*out={};
 if(!armcpu_spi_attach || !sm8550_apps_smmu_lock || !sm8550_apps_smmu_unlock)return -1;
 IODeviceMemory *m=IODeviceMemory::withRange(Base,Registers);mapping=m?m->map(kIOMapAnywhere|kIOMapInhibitCache):nullptr;OSSafeReleaseNULL(m);if(!mapping)return -1;
 mmio=reinterpret_cast<volatile uint8_t *>(mapping->getVirtualAddress());
 // Non-pageable IOKit buffers keep the pages wired. The table walker still
 // requires a small, contiguous physical pool within the SMMU's address size.
 const IOOptionBits options = IOOptionBits(kIODirectionInOut) | IOOptionBits(kIOMemoryMapperNone);
 auto *newArena = IOBufferMemoryDescriptor::inTaskWithOptions(
     kernel_task, options | kIOMapWriteCombineCache, Bytes, PAGE_SIZE);
 auto *newPool = IOBufferMemoryDescriptor::inTaskWithPhysicalMask(
     kernel_task, options | kIOMemoryPhysicallyContiguous, TableBytes,
     (PhysicalLimit - 1) & ~uint64_t(PAGE_MASK));
 int rc = newArena && newPool ? buildDmaTables(newArena, newPool) : -7;
 if (rc) {
  OSSafeReleaseNULL(newArena);
  OSSafeReleaseNULL(newPool);
  return rc;
 }
 bzero(newArena->getBytesNoCopy(), Bytes);
 clean(newPool->getBytesNoCopy(), TableBytes);

 // Serialize SMMU register programming with audio. No I/O is exposed yet.
 AppsSmmuLock guard;
 rc = guard.ready() ? gtsWifiLease178(read, readq, &lease) : -1;
 kprintf("GTSWIFI178 dma-select=%d cr0=%x id=%x/%x/%x slot=%u bank=%u asid=%u\n",
         rc, lease.cr0, lease.id0, lease.id1, lease.id2, lease.slot, lease.bank, lease.asid);
 if (rc) {
  OSSafeReleaseNULL(newArena);
  OSSafeReleaseNULL(newPool);
  return rc;
 }
 arena = newArena;
 (void)newPool; // The table arena is retained by its published descriptors.
 // All handlers precede context activation or endpoint bus mastering. If
 // either IRQ is already owned, refuse and retain resources without replay.
 int gi=armcpu_spi_attach(32+65,false,globalFault,nullptr,nullptr,nullptr);
 int ci=gi?gi:armcpu_spi_attach(32+97+lease.bank,false,contextFault,nullptr,nullptr,nullptr);
 kprintf("GTSWIFI178 dma-fault-irqs global=%d context=%d spi=%u\n",gi,ci,97+lease.bank);if(gi || ci)return -25;
 if(read(0)!=lease.cr0 || read(0x800+4*lease.slot)!=lease.smr || read(0xc00+4*lease.slot)!=lease.s2cr || (read(lease.cb)&1) || readq(lease.cb+0x20) || readq(lease.cb+0x28) || __atomic_load_n(&failed,__ATOMIC_ACQUIRE))return -30;
 leased=true;config={&tc,nullptr,&tr,nullptr,lease.id0,lease.id2,lease.asid,0,0,1,0};
 ArmSmmu4KStream stream={lease.slot,0x1401};ArmSmmu4KStreamResult check={};rc=ArmSmmu4KCheckFaultedStreams(&io,&stream,1,lease.bank,&check);if(rc)return -40-rc;
 ArmSmmu4KProgramResult program={};rc=ArmSmmu4KProgramDisabledContext(&io,lease.bank,&config,4096,&program);
 kprintf("GTSWIFI178 dma-context=%d phase=%u enabled=%u cb=%llx fsr=%x\n",rc,program.phase,program.enabled,program.context_offset,program.fault_status);if(rc)return -60-rc;
 rc=ArmSmmu4KAttachStreams(&io,&routes,&stream,1,lease.bank,&config,&check);if(rc)return -80-rc;
 ready=true;*out={static_cast<uint8_t *>(arena->getBytesNoCopy()),IOVA,Bytes};
 kprintf("GTSWIFI178 dma-ready=1 sid=1401 slot=%u bank=%u asid=%u iova=%llx bytes=%llu tables=%llu cpu=normal-nc retained=1\n",lease.slot,lease.bank,lease.asid,IOVA,(uint64_t)Bytes,(uint64_t)tr.table_pages);return 0;
}
extern "C" bool gts_wifi_dma_failed178(void){return __atomic_load_n(&failed,__ATOMIC_ACQUIRE)!=0;}
extern "C" int gts_wifi_dma_observe178(bool full) {
 if(!ready || gts_wifi_dma_failed178())return -1;AppsSmmuLock guard;if(!guard.ready())return -1;
 ArmSmmu4KStreamResult r={};int rc=full?ArmSmmu4KObserveStreams(&io,&routes,&config,&r):ArmSmmu4KObserveOwnedStreams(&io,&routes,&config,&r);
 if(rc){__atomic_store_n(&failed,1u,__ATOMIC_RELEASE);quarantine();kprintf("GTSWIFI178 dma-observe=%d fsr=%x global=%x retained=1\n",rc,r.context.fault_status,r.global_fault);}return rc;
}
extern "C" void gts_wifi_dma_sync178(uint64_t bus,size_t n,int) {
 if(!arena || !gtsWifiDmaRange178(bus,n))return;
 // CPU allocation and SMMU leaves are both normal NC. Order descriptor/data
 // ownership transfers; cache-line maintenance on an alias is unnecessary.
 __asm__ volatile("dsb sy":::"memory");
}
