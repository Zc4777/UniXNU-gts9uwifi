// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
#include "GtsGpuCp94.h"
struct GtsCopyResult96 {unsigned phase,rounds,words,guards,polls,fence,seen;int native;uint32_t mismatch_word,observed;uint64_t elapsed;};
static inline uint32_t gtsCopyPattern96(unsigned round,unsigned word){return (round?0x055aa33cu:0xa7402026u)^(word*0x9e3779b9u);}
static inline unsigned gtsCopyRun96(const GtsCpIo94 *io,NativeAdrenoRing *ring,const GtsGpuView85 *v,size_t n,GtsCopyResult96 *r){
 if(!r)return 1;*r={};r->mismatch_word=~0u;
 if(!io || !ring || !v || n!=11 || !io->healthy || !io->now || !io->idle || !io->ring.read32 || !io->cache.publish || !io->cache.acquire)return 1;
 const auto &b=v[9];uintptr_t cpu=reinterpret_cast<uintptr_t>(b.cpu);
 if(!cpu || (cpu&3) || b.bytes!=32768 || b.iova!=0x30000000 || !b.physical || (b.physical&4095) || b.physical>=(UINT64_C(1)<<36) || b.bytes>(UINT64_C(1)<<36)-b.physical || b.bytes>UINTPTR_MAX-cpu)return 1;
 r->phase=1;
 if(io->healthy(io->cookie) || ring->poisoned() || ring->submissions()!=4 || ring->lastSubmitted()!=4 || ring->completedFence()!=4 || ring->outstanding() || ring->writePointer()!=56)return 2;
 const uint32_t regs[]={0x808,0x806,0x807,0x38},expected[]={1,56,56,0};uint32_t value=0;
 for(unsigned i=0;i<4;++i)if(io->ring.read32(io->ring.cookie,regs[i],&value) || value!=expected[i])return 2;
 for(unsigned i=0;i<5;++i){const auto &a=v[i];uintptr_t p=reinterpret_cast<uintptr_t>(a.cpu);
  if(!p || !a.bytes || a.bytes>UINTPTR_MAX-p || a.bytes>(UINT64_C(1)<<36)-a.physical || a.physical>=(UINT64_C(1)<<36) || (cpu<p+a.bytes && p<cpu+b.bytes) || (b.physical<a.physical+a.bytes && a.physical<b.physical+b.bytes))return 1;
 }
 auto scratch=static_cast<volatile uint32_t *>(b.cpu);
 if(io->cache.acquire(io->cache.cookie,scratch,32768) || io->healthy(io->cookie))return 2;
 for(unsigned i=0;i<8192;++i)if(scratch[i]){r->mismatch_word=i;r->observed=scratch[i];return 2;}
 const uint64_t begin=io->now(io->cookie);const uint32_t guard=0xb16b00b5;
 for(unsigned round=0;round<2;++round){
  r->phase=2;if(io->healthy(io->cookie))return 3;
  for(unsigned i=0;i<8192;++i)scratch[i]=guard;
  for(unsigned i=0;i<3072;++i){scratch[16+i]=gtsCopyPattern96(round,i);scratch[4096+i]=~gtsCopyPattern96(round,i);}
  if(io->cache.publish(io->cache.cookie,scratch,32768) || io->healthy(io->cookie))return 3;
  uint32_t words[7]={};
  if(AdrenoPM4Type7(0x75,5,&words[0])!=AdrenoPM4Success || AdrenoPM4Type7(0x12,0,&words[6])!=AdrenoPM4Success)return 3;
  words[1]=3072;words[2]=uint32_t(b.iova+64);words[3]=0;words[4]=uint32_t(b.iova+16384);words[5]=0;
  r->native=ring->submit(words,7,&r->fence);if(r->native || r->fence!=5+round)return 4;
  GtsCpResult94 wait={};unsigned status=gtsCpWait94(io,ring,r->fence,&r->seen,&wait);r->polls+=wait.polls;
  if(status){r->native=int(status);return 5;}
  r->phase=3;
  if(io->cache.acquire(io->cache.cookie,scratch,32768) || io->healthy(io->cookie))return 6;
  for(unsigned i=0;i<8192;++i){uint32_t wanted=guard;
   if(i>=16 && i<3088)wanted=gtsCopyPattern96(round,i-16);
   if(i>=4096 && i<7168)wanted=gtsCopyPattern96(round,i-4096);
   if(scratch[i]!=wanted){r->mismatch_word=i;r->observed=scratch[i];return 7;}
   if(i<16 || (i>=3088 && i<4096) || i>=7168)++r->guards;
  }
  r->words+=3072;++r->rounds;
 }
 uint64_t now=io->now(io->cookie);if(now<begin || io->healthy(io->cookie))return 8;r->elapsed=now-begin;r->phase=4;return 0;
}
extern "C" unsigned gts_gpu_copy_run96(const GtsCpIo94 *,NativeAdrenoRing *,const GtsGpuView85 *,size_t,GtsCopyResult96 *);
