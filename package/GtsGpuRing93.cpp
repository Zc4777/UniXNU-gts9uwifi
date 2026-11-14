// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <IOKit/IOLib.h>
#include <console/serial_protos.h>
#include "ShengGmu.h"
#include "GtsGmuGx84Source.h"
#include "NativeAdrenoMemory.h"
#include "GtsGpuRing93.h"
#include "GtsGpuUserPolicy113.h"
extern "C" bool gts_gpu_user_enabled113(void);
extern "C" bool gts_gpu_runtime_active200(void);
extern "C" bool gts_runtime_write127(uint32_t,uint32_t);
static ShengGmuDevice *gtsRingDevice93;
static int (*gtsRingHealth93)(void *);
static const GtsGpuView85 *gtsRingViews93;
static NativeAdrenoRing gtsRing93;
static GtsRingResult93 gtsRingResult93;
extern "C" bool gts_gpu_copy_enabled95(void);
extern "C" bool gts_gpu_copy_enabled96(void);
extern "C" bool gts_gpu_ib_enabled97(void);
extern "C" bool gts_gpu_job_enabled98(void);
extern "C" bool gts_gpu_wire_enabled103(void);
extern "C" bool gts_gpu_process_enabled105(void);
extern "C" bool gts_gpu_render_enabled107(void);
extern "C" bool gts_gpu_process_render_enabled112(void);
static bool gtsRingExecution94;
extern "C" void gts_gpu_cp_start94(ShengGmuDevice *,NativeAdrenoRing *,const NativeAdrenoRingIo *,const NativeAdrenoRingCache *,void *,int (*)(void *),const GtsGpuView85 *,size_t);
static bool gtsRingAttempted93;
static unsigned gtsRingWrites93,gtsRingReads93;
static uint32_t gtsRingLastReg93,gtsRingLastValue93;
static int healthy93(void *){
 if(!gtsRingDevice93 || !gtsRingHealth93 || !gtsRingViews93 || gtsRingHealth93(nullptr))return -1;
 for(unsigned index=0;index<7;++index){unsigned idx=index>=5?index+4:index;auto &v=gtsRingViews93[idx];const NativeAdrenoPhysicalSpan s={0,v.physical,v.bytes};if(!NativeAdrenoPagesUncached(&s,1))return -1;}
 return 0;
}
static int read93(void *,uint32_t reg,uint32_t *v){if(!v || reg>=0x10000 || (!gts_gpu_runtime_active200() && healthy93(nullptr)))return -1;++gtsRingReads93;gtsRingLastReg93=reg;int status=gtsRingDevice93->io.read32(gtsRingDevice93->io.cookie,ShengGmuGpu,size_t(reg)*4,v);gtsRingLastValue93=*v;return status;}
static int write93(void *,uint32_t reg,uint32_t v){
 if(gts_gpu_runtime_active200())return reg<0x10000?gtsRingDevice93->io.write32(gtsRingDevice93->io.cookie,ShengGmuGpu,size_t(reg)*4,v):-1;
 if(healthy93(nullptr))return -1;bool allowed=false;
 for(const auto &op:gtsLayoutWrites93)if(op[0]==reg && op[1]==v)allowed=true;
 const uint32_t ringRegs[]={0x800,0x801,0x802,0x804,0x805,0x807,0x885,0xa98,0xa99};
 const uint32_t values[]={0x200000,0,0x20c,0x300000,0,0,0,0x300008,0};
 for(unsigned i=0;i<9;++i)if(reg==ringRegs[i] && v==values[i])allowed=true;
 if(gtsRingExecution94){bool copy=gts_gpu_copy_enabled95();bool pages=gts_gpu_copy_enabled96();bool ib=gts_gpu_ib_enabled97();bool job=gts_gpu_job_enabled98();bool wire=gts_gpu_wire_enabled103();bool process=gts_gpu_process_enabled105();bool render=gts_gpu_render_enabled107();bool child=gts_gpu_process_render_enabled112();allowed=(reg==0x807 && (v==17 || v==28 || (copy && (v==42 || v==56)) || (pages && (v==70 || v==84)) || (ib && (v==95 || v==106)) || (job && (v==128 || v==150)) || (wire && (v==198 || v==220)) || (process && (v==242 || v==264)) || (render && (v==314 || v==336 || v==358)) || (child && (v==406 || v==428 || v==450 || v==498 || v==520 || v==542)))) || (reg==0x885 && (v==1 || v==2 || (copy && (v==3 || v==4)) || (pages && (v==5 || v==6)) || (ib && (v==7 || v==8)) || (job && (v==9 || v==10)) || (wire && (v==11 || v==12)) || (process && (v==13 || v==14)) || (render && (v==15 || v==16 || v==17)) || (child && (v>=18 && v<=23))));}
 if(gtsUserRingWrite113(gts_gpu_user_enabled113(),reg,v))allowed=true;
 if(gts_gpu_user_enabled113() && gts_runtime_write127(reg,v))allowed=true;
 if(!allowed)return -1;++gtsRingWrites93;return gtsRingDevice93->io.write32(gtsRingDevice93->io.cookie,ShengGmuGpu,size_t(reg)*4,v);
}
static int barrier93(void *){__asm__ volatile("dsb sy":::"memory");return gts_gpu_runtime_active200()?0:healthy93(nullptr);}
static int publish93(void *,const volatile uint32_t *p,size_t bytes){
 bool owned=false;for(unsigned slot=1;slot<=6;++slot){unsigned i=slot>=5?slot+4:slot;if(p==gtsRingViews93[i].cpu && bytes==gtsRingViews93[i].bytes)owned=true;}
 return !owned || barrier93(nullptr)?-1:0;
}
static int acquire93(void *,volatile uint32_t *p,size_t bytes){return publish93(nullptr,p,bytes);}
extern "C" unsigned gts_gpu_ring_run93(const GtsRingIo93 *io,NativeAdrenoRing *r,const GtsGpuView85 *v,size_t n,GtsRingResult93 *result){return gtsRingPrepare93(io,r,v,n,result);}
extern "C" void gts_gpu_ring_prepare93(ShengGmuDevice *d,int (*health)(void *),const GtsGpuView85 *v,size_t n){
 if(gtsRingAttempted93)return;gtsRingAttempted93=true;gtsRingDevice93=d;gtsRingHealth93=health;gtsRingViews93=v;
 if(!v || n!=11 || healthy93(nullptr)){kprintf("GTSRING93 refused=inputs-or-cache\n");return;}
 const GtsRingIo93 io={{nullptr,write93,read93,barrier93,nullptr,nullptr},{nullptr,publish93,acquire93},nullptr,healthy93};
 kprintf("GTSRING93 begin source=official-NativeAdrenoRing UBWC=SM8550 ring-bytes=32768 IFPC=off CP-start=0\n");
 unsigned status=gts_gpu_ring_run93(&io,&gtsRing93,v,n,&gtsRingResult93);auto &r=gtsRingResult93;
 kprintf("GTSRING93 status=%u phase=%u native=%x pwrup-bytes=%lu pairs=%u regs=%u zero-words=%u writes=%u reads=%u submissions=%u CP-start=0 acceleration=0\n",status,r.phase,r.status,r.pwrup_bytes,r.verified_pairs,r.verified_registers,r.zero_words,gtsRingWrites93,gtsRingReads93,gtsRing93.submissions());
 kprintf("GTSRING93 last-reg=%x last-value=%x\n",gtsRingLastReg93,gtsRingLastValue93);
 if(!status){gtsRingExecution94=true;gts_gpu_cp_start94(d,&gtsRing93,&io.ring,&io.cache,io.cookie,io.healthy,v,n);}
 if(status){d->poisoned=1;d->hfi.poisoned=1;uint32_t reset=~0u;int s=d->io.write32(d->io.cookie,ShengGmuCore,GTSGX84_RESET,1);if(!s)s=d->io.read32(d->io.cookie,ShengGmuCore,GTSGX84_RESET,&reset);kprintf("GTSRING93 retained=1 reset-verified=%u replay=0\n",!s && reset==1);}
}
