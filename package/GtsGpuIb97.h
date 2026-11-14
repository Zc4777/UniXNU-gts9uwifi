// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
#include "GtsGpuCp94.h"
struct GtsIbResult97 {unsigned phase,rounds,words,guards,polls,fence,seen;int native;uint32_t mismatch_word,observed,command_words,marker;uint64_t elapsed;};
static inline uint32_t gtsIbPattern97(unsigned round,unsigned word){return (round?0x19b7a502u:0xa7401b97u)^(word*0x9e3779b9u);}
static inline bool gtsIbStorage97(const GtsGpuView85 &b,size_t bytes,uint64_t iova){
 uintptr_t cpu=reinterpret_cast<uintptr_t>(b.cpu);
 return cpu && !(cpu&3) && b.bytes==bytes && b.iova==iova && b.physical && !(b.physical&4095) && b.physical<(UINT64_C(1)<<36) && b.bytes<=(UINT64_C(1)<<36)-b.physical && b.bytes<=UINTPTR_MAX-cpu;
}
static inline bool gtsIbOverlap97(const GtsGpuView85 &a,const GtsGpuView85 &b){
 uintptr_t p=reinterpret_cast<uintptr_t>(a.cpu),q=reinterpret_cast<uintptr_t>(b.cpu);
 if(!p || !a.bytes || a.bytes>UINTPTR_MAX-p || a.physical>=(UINT64_C(1)<<36) || a.bytes>(UINT64_C(1)<<36)-a.physical)return true;
 return (p<q+b.bytes && q<p+a.bytes) || (a.physical<b.physical+b.bytes && b.physical<a.physical+a.bytes);
}
static inline unsigned gtsIbRun97(const GtsCpIo94 *io,NativeAdrenoRing *ring,const GtsGpuView85 *v,size_t n,GtsIbResult97 *r){
 if(!r)return 1;*r={};r->mismatch_word=~0u;
 if(!io || !ring || !v || n!=11 || !io->healthy || !io->now || !io->idle || !io->ring.read32 || !io->cache.publish || !io->cache.acquire)return 1;
 const auto &data=v[9],&command=v[10];
 if(!gtsIbStorage97(data,32768,0x30000000) || !gtsIbStorage97(command,4096,0x30008000) || gtsIbOverlap97(data,command))return 1;
 for(unsigned i=0;i<5;++i)if(gtsIbOverlap97(v[i],data) || gtsIbOverlap97(v[i],command))return 1;
 r->phase=1;
 if(io->healthy(io->cookie) || ring->poisoned() || ring->submissions()!=6 || ring->lastSubmitted()!=6 || ring->completedFence()!=6 || ring->outstanding() || ring->writePointer()!=84)return 2;
 const uint32_t regs[]={0x808,0x806,0x807,0x38},expected[]={1,84,84,0};uint32_t value=0;
 for(unsigned i=0;i<4;++i)if(io->ring.read32(io->ring.cookie,regs[i],&value) || value!=expected[i])return 2;
 auto scratch=static_cast<volatile uint32_t *>(data.cpu);auto commands=static_cast<volatile uint32_t *>(command.cpu);
 if(io->cache.acquire(io->cache.cookie,commands,4096) || io->healthy(io->cookie))return 2;
 for(unsigned i=0;i<1024;++i)if(commands[i]){r->mismatch_word=i;r->observed=commands[i];return 2;}
 const uint64_t begin=io->now(io->cookie);const uint32_t guard=0xb16b00b5,commandGuard=0x97c0de55;
 uint32_t ib[2][11]={};
 for(unsigned round=0;round<2;++round){auto &w=ib[round];
  if(AdrenoPM4Type7(0x3d,3,&w[0])!=AdrenoPM4Success || AdrenoPM4Type7(0x75,5,&w[4])!=AdrenoPM4Success || AdrenoPM4Type7(0x12,0,&w[10])!=AdrenoPM4Success)return 3;
  w[1]=uint32_t(data.iova);w[2]=0;w[3]=0x97ad7401u+round;
  w[5]=3072;w[6]=uint32_t(data.iova+64);w[7]=0;w[8]=uint32_t(data.iova+16384);w[9]=0;
 }
 for(unsigned i=0;i<1024;++i)commands[i]=commandGuard;
 for(unsigned round=0;round<2;++round)for(unsigned i=0;i<11;++i)commands[16+round*64+i]=ib[round][i];
 if(io->cache.publish(io->cache.cookie,commands,4096) || io->healthy(io->cookie))return 3;
 for(unsigned round=0;round<2;++round){
  r->phase=2;if(io->healthy(io->cookie))return 3;
  for(unsigned i=0;i<8192;++i)scratch[i]=guard;
  scratch[0]=~(0x97ad7401u+round);
  for(unsigned i=0;i<3072;++i){scratch[16+i]=gtsIbPattern97(round,i);scratch[4096+i]=~gtsIbPattern97(round,i);}
  if(io->cache.publish(io->cache.cookie,scratch,32768) || io->healthy(io->cookie))return 3;
  uint32_t words[4]={};if(AdrenoPM4Type7(0x3f,3,&words[0])!=AdrenoPM4Success)return 3;
  words[1]=uint32_t(command.iova+64+round*256);words[2]=0;words[3]=11;
  r->native=ring->submit(words,4,&r->fence);if(r->native || r->fence!=7+round)return 4;
  GtsCpResult94 wait={};unsigned status=gtsCpWait94(io,ring,r->fence,&r->seen,&wait);r->polls+=wait.polls;
  if(status){r->native=int(status);return 5;}
  r->phase=3;
  if(io->cache.acquire(io->cache.cookie,scratch,32768) || io->cache.acquire(io->cache.cookie,commands,4096) || io->healthy(io->cookie))return 6;
  r->marker=scratch[0];
  for(unsigned i=0;i<8192;++i){uint32_t wanted=guard;
   if(!i)wanted=0x97ad7401u+round;
   if(i>=16 && i<3088)wanted=gtsIbPattern97(round,i-16);
   if(i>=4096 && i<7168)wanted=gtsIbPattern97(round,i-4096);
   if(scratch[i]!=wanted){r->mismatch_word=i;r->observed=scratch[i];return 7;}
   if((i && i<16) || (i>=3088 && i<4096) || i>=7168)++r->guards;
  }
  for(unsigned i=0;i<1024;++i){uint32_t wanted=commandGuard;
   if(i>=16 && i<27)wanted=ib[0][i-16];if(i>=80 && i<91)wanted=ib[1][i-80];
   if(commands[i]!=wanted){r->mismatch_word=8192+i;r->observed=commands[i];return 8;}++r->command_words;
  }
  r->words+=3072;++r->rounds;
 }
 uint64_t now=io->now(io->cookie);if(now<begin || io->healthy(io->cookie))return 9;r->elapsed=now-begin;r->phase=4;return 0;
}
extern "C" unsigned gts_gpu_ib_run97(const GtsCpIo94 *,NativeAdrenoRing *,const GtsGpuView85 *,size_t,GtsIbResult97 *);
