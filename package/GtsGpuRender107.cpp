// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <IOKit/IOLib.h>
#include <console/serial_protos.h>
#include "ShengGmu.h"
#include "GtsGpuRender107.h"
extern "C" IOReturn gts_gpu_render_gate107(unsigned (*)(void *,NativeAdrenoVm *,NativeAdrenoSubmit *,NativeAdrenoRing *),void *);
extern "C" void gts_gpu_cp_quarantine94(ShengGmuDevice *);
#include <IOKit/IODeviceMemory.h>
#include <libkern/c++/OSSharedPtr.h>
#include "GtsGpuZap110.h"
static NativeAdrenoMemory gtsZapMetadata110;
static GtsZapStorage110 gtsZapStorage110;
static GtsZapResult110 gtsZapResult110;
static const GtsCpIo94 *gtsZapCpIo110;
static bool gtsZapReady110;
static int zapHealthy110(void *){return gtsZapCpIo110->healthy(gtsZapCpIo110->cookie);}
static int zapMetadata110(void *,const uint8_t *bytes,size_t size,uint64_t *pa){
 if(size!=4096 || gtsZapMetadata110.allocate(size,40,true,size) || gtsZapMetadata110.spanCount()!=1 || gtsZapMetadata110.makeWriteCombined())return -1;
 auto out=static_cast<volatile uint8_t *>(gtsZapMetadata110.mapping());if(!out)return -1;
 for(size_t i=0;i<size;++i)out[i]=bytes[i];
 if(gtsZapMetadata110.publishForDevice(0,size,false) || gtsZapMetadata110.holdForDevice())return -1;
 *pa=gtsZapMetadata110.spans()[0].physical;return 0;
}
static int zapRegion110(void *,const uint8_t *fw,const GtsZapPlan110 *p){
 // This exact no-map region and size are confirmed in all four DTBs of this device's original vendor_boot.
 IODeviceMemory *memory=IODeviceMemory::withRange(0x9b09a000,0x2000);OSSharedPtr<IOMemoryMap> map;
 if(memory){map=OSSharedPtr<IOMemoryMap>(memory->map(kIOMapAnywhere|kIOMapWriteCombineCache),OSNoRetain);memory->release();}
 if(!map || map->getLength()!=0x2000 || p->load_memory>0x2000 || p->load_bytes>p->load_memory)return -1;
 auto out=reinterpret_cast<volatile uint8_t *>(map->getVirtualAddress());if(!out)return -1;
 for(unsigned i=0;i<0x2000;++i)out[i]=0;
 for(unsigned i=0;i<p->load_bytes;++i)out[i]=fw[p->load_offset+i];
 __asm__ volatile("dsb sy":::"memory");return 0; // CPU mapping is released before PAS_AUTH_AND_RESET.
}
extern "C" __attribute__((noinline)) void gts_gpu_zap_smc110(uint64_t *v){
 register uint64_t x0 asm("x0")=v[0],x1 asm("x1")=v[1],x2 asm("x2")=v[2],x3 asm("x3")=v[3];
 register uint64_t x4 asm("x4")=v[4],x5 asm("x5")=0,x6 asm("x6")=v[6],x7 asm("x7")=0;
 __asm__ volatile("smc #0":"+r"(x0),"+r"(x1),"+r"(x2),"+r"(x3),"+r"(x4),"+r"(x5),"+r"(x6),"+r"(x7)::"x8","x9","x10","x11","x12","x13","x14","x15","x16","x17","memory");
 v[0]=x0;v[1]=x1;v[6]=x6;
}
static void zapScm110(void *,uint32_t fn,uint32_t args,uint64_t a,uint64_t b,uint64_t c,int64_t *status,uint64_t *result){
 uint64_t first=fn,resumeToken=0;unsigned resumed=0,busy=0;const uint64_t start=gtsZapCpIo110->now(gtsZapCpIo110->cookie);
 for(;;){
  if(zapHealthy110(nullptr)){*status=-1001;*result=0;return;}
  uint64_t v[7]={first,args,a,b,c,0,resumeToken};gts_gpu_zap_smc110(v);
  if(v[0]!=1 && int64_t(v[0])!=-12){*status=int64_t(v[0]);*result=v[1];return;}
  uint64_t now=gtsZapCpIo110->now(gtsZapCpIo110->cookie);
  if(now<start || now-start>2000000 || ++resumed>1000){*status=-1002;*result=v[1];return;}
  if(v[0]==1){first=1;resumeToken=v[6];continue;}
  if(++busy>20){*status=-12;*result=v[1];return;}IOSleep(30);first=fn;resumeToken=0;
 }
}
static void zapProgress110(void *,const GtsZapResult110 *r){kprintf("GTSZAP110 begin-phase=%u PAS=13 reserved=9b09a000/2000 metadata-pa=%llx\n",r->phase,(unsigned long long)r->metadata_pa);}
extern "C" unsigned gts_gpu_zap_decode110(uint8_t *out,size_t size){return gtsZapDecode110(out,size);}
extern "C" unsigned gts_gpu_zap_plan110(const uint8_t *fw,size_t size,GtsZapPlan110 *p){return gtsZapPlan110(fw,size,p);}
extern "C" unsigned gts_gpu_zap_run110(const GtsZapIo110 *io,GtsZapStorage110 *s,GtsZapResult110 *r){return gtsZapRun110(io,s,r);}
extern "C" unsigned gts_gpu_zap_prepare110(const GtsCpIo94 *io){
 gtsZapCpIo110=io;const GtsZapIo110 z={nullptr,zapHealthy110,zapMetadata110,zapRegion110,zapScm110,zapProgress110};
 unsigned code=gts_gpu_zap_run110(&z,&gtsZapStorage110,&gtsZapResult110);const auto &r=gtsZapResult110;
 gtsZapReady110=code==0;kprintf("GTSZAP110 status=%u phase=%u a0=%lld a1=%llx meta=%u load-region=%u Samsung-signature=required no-direct-TRUST-write=1 secure-packet-in-first-RB=%u\n",code,r.phase,(long long)r.a0,(unsigned long long)r.a1,r.metadata_bytes,r.region_bytes,code?0:1);return code;
}

extern "C" void gts_gpu_user_enable113(void);
extern "C" void gts_gpu_process_render_start112(ShengGmuDevice *,const GtsCpIo94 *);
static NativeAdrenoUserClient gtsRenderClient107;
static GtsRenderStorage107 gtsRenderStorage107;
static GtsRenderResult107 gtsRenderResult107;
static bool gtsRenderAttempted107,gtsRenderEnabled107;
extern "C" bool gts_gpu_render_enabled107(void){return gtsRenderEnabled107;}
extern "C" bool gts_gpu_zap_ready110(void){return gtsRenderEnabled107 && gtsZapReady110;}
static unsigned renderWork107(void *p,NativeAdrenoVm *vm,NativeAdrenoSubmit *driver,NativeAdrenoRing *ring){return gtsRenderRun107(&gtsRenderClient107,vm,driver,ring,static_cast<const GtsCpIo94 *>(p),&gtsRenderStorage107,&gtsRenderResult107);}
extern "C" void gts_gpu_render_start107(ShengGmuDevice *d,const GtsCpIo94 *io){
 if(gtsRenderAttempted107)return;gtsRenderAttempted107=true;
 if(!d || !io || !io->healthy || io->healthy(io->cookie)){kprintf("GTSRENDER112 refused=unhealthy\n");return;}
 kprintf("GTSRENDER112 begin producer=actual-Turnip-Mesa A740-chip=43050a01 tasks=2D-fill,compute-1024,triangle-64x64 source-IBs=thread-bit27-only no-concurrent-binning=1 GPU-readback=CP-MEMCPY16 cache-clean-invalidate-blit=1 WFI-WFM-before-CP-copy=1 Samsung-zap-PAS13=1 userspace-enabled=0\n");
 if(gts_gpu_zap_prepare110(io)){kprintf("GTSRENDER112 refused=Samsung-zap-authentication\n");gts_gpu_cp_quarantine94(d);return;}
 gtsRenderEnabled107=true;IOReturn gate=gts_gpu_render_gate107(renderWork107,const_cast<GtsCpIo94 *>(io));gtsRenderEnabled107=false;const auto &r=gtsRenderResult107;
 kprintf("GTSRENDER112 status=%x phase=%u native=%x method=%u completed=%u fence=%u/%u checked=%u triangle=%u other=%u polls=%u client-live=%lu retained-on-error=1 Metal=0 graphics=0\n",gate,r.phase,r.status,r.method,r.completed,r.fence,r.seen,r.checked,r.triangle,r.other,r.polls,gtsRenderClient107.liveObjects());
 kprintf("GTSRENDER112 result-code=%u attempted=%u failed-mask=%x visibility-mask=%x probe-mask=%x\n",r.code,r.attempted,r.failure_mask,r.visibility_mask,r.probe_mask);
 for(unsigned i=0;i<r.attempted && i<3;++i)kprintf("GTSRENDER112 case=%u errors=%u first=%u expected=%x observed=%x cpu=%x/%x/%x/%x gpu-readback=%x/%x/%x/%x\n",i,r.errors[i],r.first_index[i],r.expected[i],r.observed[i],r.sample[i][0],r.sample[i][1],r.sample[i][2],r.sample[i][3],r.shadow[i][0],r.shadow[i][1],r.shadow[i][2],r.shadow[i][3]);
 if(gate){
  uint32_t gx=3;
  if(!d->io.read32(d->io.cookie,ShengGmuCore,0x14340,&gx) && !(gx&3)){
   const uint32_t registers[]={0x201,0x210,0x821,0x823,0x825,0x928,0x929,0x92a,0x92b,0x92c,0x92d,0x92e,0x92f,0x930,0x939,0x93a,0x93b,0x943,0x944,0x945,0xf400,0xfc00,0xfc01,0xab00,0x8c00,0xa9bf};
   for(auto at:registers){uint32_t value=~0u;int status=d->io.read32(d->io.cookie,ShengGmuGpu,size_t(at)*4,&value);kprintf("GTSRENDER112 diagnostic-reg=%x value=%x status=%d\n",at,value,status);}
  }
  gts_gpu_cp_quarantine94(d);
 }else gts_gpu_process_render_start112(d,io);
}

extern "C" unsigned gts_gpu_render_decode107(unsigned round,unsigned index,uint8_t *out,size_t size){return gtsRenderDecode107(round,index,out,size);}

#include "GtsGpuProcessRender112.h"
extern "C" IOReturn gts_gpu_process_render_gate112(unsigned,GtsProcessRenderWork112,void *,GtsProcessRenderResult112 *);
static bool gtsProcessRenderAttempted112,gtsProcessRenderEnabled112;
static NativeAdrenoUserClient gtsProcessRenderClient112;
static GtsRenderStorage107 gtsProcessRenderStorage112;
static GtsRenderResult107 gtsProcessRenderResult112;
struct GtsProcessRenderWorkState112 {const GtsCpIo94 *io;unsigned baseline;uint64_t scope;};
static GtsProcessRenderWorkState112 gtsProcessRenderWorkState112;
extern "C" bool gts_gpu_process_render_enabled112(void){return gtsProcessRenderEnabled112;}
static unsigned processRenderWork112(void *cookie,NativeAdrenoVm *vm,NativeAdrenoSubmit *driver,NativeAdrenoRing *ring){
 auto s=static_cast<GtsProcessRenderWorkState112 *>(cookie);
 return gtsRenderRunAt112(&gtsProcessRenderClient112,vm,driver,ring,s->io,&gtsProcessRenderStorage112,&gtsProcessRenderResult112,s->baseline,s->scope);
}
extern "C" void gts_gpu_process_render_start112(ShengGmuDevice *d,const GtsCpIo94 *io){
 if(gtsProcessRenderAttempted112)return;gtsProcessRenderAttempted112=true;
 if(!d || !io || !io->healthy || io->healthy(io->cookie)){kprintf("GTSPROCR112 refused=unhealthy\n");return;}
 unsigned cycles=0,checked=0;IOReturn status=kIOReturnNotReady;
 for(unsigned cycle=0;cycle<2;++cycle){
  GtsProcessRenderResult112 gate={};gtsProcessRenderResult112={};gtsProcessRenderWorkState112={io,17+3*cycle,uint64_t(4+cycle)<<32};
  kprintf("GTSPROCR112 begin cycle=%u actual-child-VM=1 shared-IOVA=100000000 scope=%llx userspace-enabled=0\n",cycle,(unsigned long long)gtsProcessRenderWorkState112.scope);
  gtsProcessRenderEnabled112=true;status=gts_gpu_process_render_gate112(cycle,processRenderWork112,&gtsProcessRenderWorkState112,&gate);gtsProcessRenderEnabled112=false;const auto &r=gtsProcessRenderResult112;
  bool valid=!status && !gate.code && gate.phase==10 && !gate.live_before && !gate.live_after && gate.child_ttbr!=gate.kernel_ttbr && gate.seen_ttbr==gate.child_ttbr && gate.restored_ttbr==gate.kernel_ttbr && r.phase==6 && !r.code && r.completed==3 && r.checked==6144 && !r.failure_mask && !r.visibility_mask && !r.probe_mask && !gtsProcessRenderClient112.liveObjects() && !io->healthy(io->cookie);
  if(valid){++cycles;checked+=r.checked;}else if(!status)status=kIOReturnIOError;
  kprintf("GTSPROCR112 cycle=%u status=%x gate-phase=%u code=%u work-code=%u render-phase=%u completed=%u fence=%u/%u checked=%u triangle=%u other=%u failed-mask=%x visibility-mask=%x probe-mask=%x client-live=%lu live-vms=%u/%u asid=%u\n",cycle,status,gate.phase,gate.code,gate.work_code,r.phase,r.completed,r.fence,r.seen,r.checked,r.triangle,r.other,r.failure_mask,r.visibility_mask,r.probe_mask,gtsProcessRenderClient112.liveObjects(),gate.live_before,gate.live_after,gate.asid);
  kprintf("GTSPROCR112 tables cycle=%u kernel=%llx child=%llx observed=%llx restored=%llx create=%x forget=%x destroy=%x read=%x\n",cycle,(unsigned long long)gate.kernel_ttbr,(unsigned long long)gate.child_ttbr,(unsigned long long)gate.seen_ttbr,(unsigned long long)gate.restored_ttbr,gate.create_status,gate.forget_status,gate.destroy_status,gate.read_status);
  for(unsigned i=0;i<r.attempted && i<3;++i)kprintf("GTSPROCR112 case cycle=%u index=%u errors=%u cpu=%x/%x/%x/%x gpu=%x/%x/%x/%x\n",cycle,i,r.errors[i],r.sample[i][0],r.sample[i][1],r.sample[i][2],r.sample[i][3],r.shadow[i][0],r.shadow[i][1],r.shadow[i][2],r.shadow[i][3]);
  if(!valid)break;
 }
 kprintf("GTSPROCR112 status=%x cycles=%u checked=%u target-fence=23 child-BOs-freed-on-success=1 kernel-restored-on-success=1 userspace-enabled=0 Metal=0 graphics=0\n",status,cycles,checked);
 if(status)gts_gpu_cp_quarantine94(d);else gts_gpu_user_enable113();
}
