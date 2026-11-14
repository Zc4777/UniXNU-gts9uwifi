// SPDX-License-Identifier: BSD-2-Clause-Patent
#ifndef GTS_GMU_HFI78_H
#define GTS_GMU_HFI78_H
#include "GtsGmuShared75.h"
#include "AdrenoHfi.h"
struct GtsGmuHfiIo78 {void *cookie;int (*stopped)(void *);int (*barrier)(void *);};
struct GtsGmuHfiResult78 {unsigned phase,memory_changed,verified;uint32_t mismatch_word,observed,expected;};
// This function never notifies the GMU or publishes a command. The board must keep it reset.
// The callback is deliberately refusing: a later attempted send poisons instead of pretending delivery.
static int gtsHfiNoNotify78(void *){return -1;}
static uint32_t gtsHfiExpected78(size_t word,uint32_t iova){
 if(word<6){const uint32_t h[]={0,168,6,12,3,3};return h[word];}
 if(word>=42)return 0;
 const unsigned queue=(unsigned)((word-6)/12),field=(unsigned)((word-6)%12);
 switch(field){case 0:return 1;case 1:return iova+(queue+1)*4096;case 2:return 0xa00|queue;case 3:return 1024;case 6:case 7:case 8:return 1;default:return 0;}
}
static unsigned gtsHfiInitialize78(const GtsGmuCpuPayload75 *p,const GtsGmuHfiIo78 *io,AdrenoHfi *h,GtsGmuHfiResult78 *r){
 if(!p || !io || !h || !r || !io->stopped || !io->barrier)return 1;
 const uint64_t cpu=(uintptr_t)p->cpu,handle=(uintptr_t)h,result=(uintptr_t)r,proof=(uintptr_t)p,callbacks=(uintptr_t)io;
 if(!cpu || (cpu&4095) || p->bytes!=16384 || p->iova!=0x60008000 || !p->physical || (p->physical&4095) || p->physical>(UINT64_C(1)<<36)-16384 || cpu>UINTPTR_MAX-16384)return 1;
 if(handle>UINTPTR_MAX-sizeof(*h) || result>UINTPTR_MAX-sizeof(*r) || proof>UINTPTR_MAX-sizeof(*p) || callbacks>UINTPTR_MAX-sizeof(*io))return 1;
 if((handle<cpu+16384 && cpu<handle+sizeof(*h)) || (result<cpu+16384 && cpu<result+sizeof(*r)) || (proof<cpu+16384 && cpu<proof+sizeof(*p)) || (callbacks<cpu+16384 && cpu<callbacks+sizeof(*io)))return 1;
 // Refuse to reset/reinitialize any existing transport or queue, even while hardware reports reset.
 if(h->shared || h->iova || h->sequence || h->pending_header || h->poisoned || h->notify)return 2;
 *r={};r->phase=1;if(io->stopped(io->cookie))return 3;
 auto memory=static_cast<volatile uint32_t *>(p->cpu);
 for(size_t i=0;i<4096;++i)if(memory[i]){r->mismatch_word=(uint32_t)i;r->observed=memory[i];return 4;}
 r->phase=2;r->memory_changed=1;
 if(AdrenoHfiInitializeStopped(h,memory,16384,p->iova,nullptr,gtsHfiNoNotify78)!=AdrenoHfiSuccess)return 5;
 if(io->barrier(io->cookie) || io->stopped(io->cookie)){h->poisoned=1;return 3;}
 r->phase=3;
 for(size_t i=0;i<4096;++i){uint32_t expected=gtsHfiExpected78(i,(uint32_t)p->iova),observed=memory[i];
  if(observed!=expected){r->mismatch_word=(uint32_t)i;r->observed=observed;r->expected=expected;h->poisoned=1;return 6;}
 }
 if(h->shared!=memory || h->iova!=p->iova || h->sequence || h->pending_header || h->poisoned || h->skipped){h->poisoned=1;return 7;}
 if(io->barrier(io->cookie) || io->stopped(io->cookie)){h->poisoned=1;return 3;}
 r->phase=4;r->verified=1;return 0;
}
#endif
