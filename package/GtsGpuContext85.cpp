// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <IOKit/IODeviceMemory.h>
#include <IOKit/IOLib.h>
#include <console/serial_protos.h>
#include "NativeAdrenoGpuContext.h"
#include "GtsGpuStage85.h"
#include "GtsGpuPolicy85.h"
#include "GtsGpuSqe87.h"
#include "ShengGmu.h"
#include "GtsGmuGx84Source.h"
#include "GtsSmmuFault77.h"

// Upstream NativeAdrenoRing now owns native_adreno_table_switches.
static uint8_t *gtsGpuCanonical86;
static GtsGpuFirmwareResult86 gtsGpuFirmwareResult86;
extern "C" void gts_gpu_init88(ShengGmuDevice *,int (*)(void *),const GtsGpuView85 *,size_t);
static bool gtsGpuAttempted85;
static IOMemoryMap *gtsGpuMap85;
static volatile uint32_t *gtsGpuSmmu85;
static ShengGmuDevice *gtsGpuDevice85;
static GtsGpuView85 gtsGpuViews85[GpuBufferCount];
static GtsGpuStageResult85 gtsGpuStageResult85;
static NativeAdrenoGmuContextReport gtsGpuReport85;
static const size_t gtsGmuOffsets85[]={0x21000,0x21004,0x21010,0x21020,0x21024,0x21028,0x2102c,0x21030,0x21038,0x21058,0x1004,0x808,0xc08};
static uint32_t gtsGmuSnapshot85[sizeof(gtsGmuOffsets85)/sizeof(size_t)];
extern "C" bool gts_gpu_runtime_active200(void);
static int gtsGpuHealth85(void *){
 auto d=gtsGpuDevice85;if(!d || d->poisoned || d->hfi.poisoned || !d->startup.completed)return -1;
 const size_t at[]={GTSGX84_RESET,GTSGX84_HFI,GTSGX84_AO,GTSGX84_INFO,GTSGX84_POWER};
 uint32_t v[5]={};for(unsigned i=0;i<5;++i)if(d->io.read32(d->io.cookie,ShengGmuCore,at[i],&v[i]))return -1;
 if(v[0] || v[1]!=1 || (v[2]&(1u<<29)) || (v[3]&0x800000) || (v[4]&3))return -1;
 __asm__ volatile("dsb sy":::"memory");
 if(gts_gpu_runtime_active200())return 0; // latched GPU faults belong to upstream hangcheck/recovery
 return gtsGpuSmmu85 && (gtsGpuSmmu85[0x48/4] || gtsSmmuFaults77(gtsGpuSmmu85[0x20058/4]))?-1:0;
}
static int gpuRead85(void *,size_t o,uint32_t *v){if(!v || !gtsGpuOffset85(o,4) || gtsGpuHealth85(nullptr))return -1;*v=gtsGpuSmmu85[o/4];return 0;}
static int gpuRead64_85(void *,size_t o,uint64_t *v){if(!v || !gtsGpuOffset85(o,8) || gtsGpuHealth85(nullptr))return -1;*v=*reinterpret_cast<volatile uint64_t *>(reinterpret_cast<uintptr_t>(gtsGpuSmmu85)+o);return 0;}
// Only bank0 (including its TLB maintenance), CBAR/CBA2R and two GPU routes. Never global reset or bank1.
static int gpuWrite85(void *,size_t o,uint32_t v){if(!gtsGpuOffset85(o,4) || !gpuWritable85(o,4) || gtsGpuHealth85(nullptr))return -1;gtsGpuSmmu85[o/4]=v;__asm__ volatile("dsb sy":::"memory");return 0;}
static int gpuWrite64_85(void *,size_t o,uint64_t v){if(!gtsGpuOffset85(o,8) || !gpuWritable85(o,8) || gtsGpuHealth85(nullptr))return -1;*reinterpret_cast<volatile uint64_t *>(reinterpret_cast<uintptr_t>(gtsGpuSmmu85)+o)=v;__asm__ volatile("dsb sy":::"memory");return 0;}
static int gpuBarrier85(void *){__asm__ volatile("dsb sy":::"memory");return gtsGpuHealth85(nullptr);}
static void gpuProgress85(uint32_t step){kprintf("GTSGPU87 context-step=%u bank=0 asid=2 slots=0/1 sids=0/1\n",step);}
static bool gtsGmuUnchanged85(){
 for(unsigned i=0;i<sizeof(gtsGmuOffsets85)/sizeof(size_t);++i)if(gtsGpuSmmu85[gtsGmuOffsets85[i]/4]!=gtsGmuSnapshot85[i])return false;
 return !gtsGpuHealth85(nullptr);
}
static void gpuStop85(){
 auto d=gtsGpuDevice85;d->poisoned=1;d->hfi.poisoned=1;uint32_t v=~0u;
 int s=d->io.write32(d->io.cookie,ShengGmuCore,GTSGX84_RESET,1);
 if(!s)s=d->io.read32(d->io.cookie,ShengGmuCore,GTSGX84_RESET,&v);
 kprintf("GTSGPU87 stopped=1 reset-verified=%u retained=1 acceleration=0\n",!s && v==1);
}
static NativeAdrenoVm *gtsGpuOwnerVm99;
static NativeAdrenoGpuContext *gtsGpuOwnerContext104;
extern "C" NativeAdrenoGpuContext *gts_gpu_owner_context104(void){return gtsGpuOwnerContext104 && !gtsGpuHealth85(nullptr)?gtsGpuOwnerContext104:nullptr;}
extern "C" NativeAdrenoVm *gts_gpu_owner_vm99(void){return gtsGpuOwnerVm99 && !gtsGpuHealth85(nullptr)?gtsGpuOwnerVm99:nullptr;}
extern "C" void gts_gpu_prepare87(ShengGmuDevice *device){
 if(gtsGpuAttempted85)return;gtsGpuAttempted85=true;gtsGpuDevice85=device;
 if(gtsGpuHealth85(nullptr)){kprintf("GTSGPU87 refused=unhealthy-GX\n");return;}
 // Materialize a separate owned canonical image before any bank0/cache changes; retain it on every outcome.
 gtsGpuCanonical86=static_cast<uint8_t *>(IOMalloc(gtsGpuSqeBytes86));
 if(!gtsGpuCanonical86){kprintf("GTSFW87 refused=allocation\n");return;}
 unsigned decoded=gts_gpu_decode86(gtsGpuSqeHex86,sizeof(gtsGpuSqeHex86)-1,gtsGpuSqeBytes86,gtsGpuSqeSha86,gtsGpuCanonical86,gtsGpuSqeBytes86,&gtsGpuFirmwareResult86);
 kprintf("GTSFW87 decode-status=%u phase=%u bytes=%lu verified=%u\n",decoded,gtsGpuFirmwareResult86.phase,gtsGpuFirmwareResult86.decoded,gtsGpuFirmwareResult86.verified);
 for(unsigned i=0;i<8;++i){const auto d=gtsGpuFirmwareResult86.digest+4*i;const auto e=gtsGpuSqeSha86+4*i;kprintf("GTSFW87 digest-part=%u actual=%02x%02x%02x%02x expected=%02x%02x%02x%02x\n",i,d[0],d[1],d[2],d[3],e[0],e[1],e[2],e[3]);}
 kprintf("GTSFW87 source-va=%llx chars=%lu bad-character=%lu observed-pair=%x section=DATA/gts_sqe87\n",(uint64_t)reinterpret_cast<uintptr_t>(gtsGpuSqeHex86),sizeof(gtsGpuSqeHex86)-1,gtsGpuFirmwareResult86.bad_character,gtsGpuFirmwareResult86.observed_pair);
 if(decoded){gpuStop85();return;}
 IODeviceMemory *m=IODeviceMemory::withRange(0x3da0000,0x40000);gtsGpuMap85=m?m->map(kIOMapAnywhere|kIOMapInhibitCache):nullptr;OSSafeReleaseNULL(m);
 if(!gtsGpuMap85){kprintf("GTSGPU87 refused=smmu-map\n");return;}
 gtsGpuSmmu85=reinterpret_cast<volatile uint32_t *>(gtsGpuMap85->getVirtualAddress());
 if(gtsGpuSmmu85[0x20/4]!=0x4c017e18 || gtsGpuSmmu85[0x24/4]!=0x40000016 || gtsGpuSmmu85[0x28/4]!=0x5511 ||
   (gtsGpuSmmu85[0x20000/4]&1) || gtsGpuHealth85(nullptr)){kprintf("GTSGPU87 refused=smmu-state\n");return;}
 for(unsigned i=0;i<24;++i){uint32_t smr=gtsGpuSmmu85[(0x800+4*i)/4],route=gtsGpuSmmu85[(0xc00+4*i)/4];
  if((i==2 && (smr!=0x80000005 || route!=1)) || (i!=2 && (smr&0x80000000)) || (i<2 && route!=0x20000)){
   kprintf("GTSGPU87 refused=stream slot=%u smr=%x route=%x\n",i,smr,route);return;
  }
 }
 for(unsigned i=0;i<sizeof(gtsGmuOffsets85)/sizeof(size_t);++i)gtsGmuSnapshot85[i]=gtsGpuSmmu85[gtsGmuOffsets85[i]/4];
 const ArmSmmu4KIo io={nullptr,0x40000,gpuRead85,gpuRead64_85,gpuWrite85,gpuWrite64_85,gpuBarrier85};
 // This object, tables, routes and all buffers survive every result; no implicit destructor cleanup.
 static NativeAdrenoGpuContext context;const unsigned slots[]={0,1};const uint16_t sids[]={0,1};
 kprintf("GTSGPU87 begin source=Samsung-original sqe-bytes=%lu native4k=1 cpu-wc=1 no-CP=1\n",gtsGpuSqeBytes86);
 IOReturn status=context.bringUp(&io,0,2,slots,sids,gpuProgress85,&gtsGpuReport85);const auto &r=gtsGpuReport85;
 kprintf("GTSGPU87 context-status=%x step=%u program=%u writes=%u enabled=%u readback=%u route=%u routes=%u spans=%u oas=%u ias=%u gmu-unchanged=%u\n",status,r.step,r.program_status,r.program_writes,r.program_enabled,r.program_readback_valid,r.route_status,r.routes_verified,r.spans,r.output_bits,context.inputBits(),gtsGmuUnchanged85());
 if(status || !context.ready() || !gtsGmuUnchanged85()){gpuStop85();return;}
 for(unsigned i=0;i<GpuBufferCount;++i){const auto &b=context.buffer(i);
  if(b.quarantined() || !b.writeCombined() || !b.mapping() || b.spanCount()!=1 || b.spans()[0].bytes!=b.bytes() || !NativeAdrenoPagesUncached(b.spans(),b.spanCount())){gpuStop85();return;}
  const uint64_t iovas[]={GpuSqeIova,GpuRingIova,GpuMemptrsIova,GpuPwrupIova,GpuScratchIova,GpuPreemptRecordIova,GpuPreemptRecord1Iova,GpuPreemptSmmuIova,GpuPreemptSmmu1Iova,GpuRing1Iova,GpuMemptrs1Iova};
  gtsGpuViews85[i]={b.mapping(),b.spans()[0].physical,b.bytes(),iovas[i]};
  kprintf("GTSGPU87 buffer=%u pa=%llx bytes=%llx iova=%llx\n",i,gtsGpuViews85[i].physical,gtsGpuViews85[i].bytes,gtsGpuViews85[i].iova);
 }
 unsigned stage=gts_gpu_stage86(gtsGpuCanonical86,gtsGpuSqeBytes86,gtsGpuSqeSha86,gtsGpuViews85[0],gtsGpuHealth85,nullptr,&gtsGpuStageResult85);
 const auto &s=gtsGpuStageResult85;bool preserved=gtsGmuUnchanged85();
 kprintf("GTSGPU87 sqe-status=%u phase=%u hash=%u copied=%lu checked=%lu verified=%u gmu-unchanged=%u retained=1 cp-started=0 acceleration=0\n",stage,s.phase,s.hash,s.copied,s.checked,s.verified,preserved);
 for(unsigned i=0;i<8;++i){const auto d=s.digest+4*i;kprintf("GTSFW87 after-context digest-part=%u actual=%02x%02x%02x%02x\n",i,d[0],d[1],d[2],d[3]);}
 if(stage || !preserved)gpuStop85();
 else {gtsGpuOwnerContext104=&context;gtsGpuOwnerVm99=context.vm();gts_gpu_init88(device,gtsGpuHealth85,gtsGpuViews85,GpuBufferCount);}
}

extern "C" void gts_gpu_context_fault94(void){
 if(!gtsGpuSmmu85)return;__asm__ volatile("dsb sy":::"memory");
 kprintf("GTSCP94 SMMU gfsr=%x fsr=%x far=%x/%x fsynr=%x sctlr=%x streams=%x/%x routes=%x/%x\n",gtsGpuSmmu85[0x48/4],gtsGpuSmmu85[0x20058/4],gtsGpuSmmu85[0x20060/4],gtsGpuSmmu85[0x20064/4],gtsGpuSmmu85[0x20068/4],gtsGpuSmmu85[0x20000/4],gtsGpuSmmu85[0x800/4],gtsGpuSmmu85[0x804/4],gtsGpuSmmu85[0xc00/4],gtsGpuSmmu85[0xc04/4]);
}
