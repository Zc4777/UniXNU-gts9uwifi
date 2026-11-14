// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
#include "NativeAdrenoCpInit.h"
#include "NativeAdrenoPwrup.h"
#include "NativeAdrenoPwrupRegs.h"
#include "AdrenoPM4.h"
#include "GtsGpuStage85.h"
struct GtsCpIo94 {NativeAdrenoRingIo ring;NativeAdrenoRingCache cache;void *cookie;int (*healthy)(void *);uint64_t (*now)(void *);int (*idle)(void *);};
struct GtsCpResult94 {unsigned phase;int native;uint32_t init_fence,init_seen,write_fence,write_seen,scratch,polls,started;uint64_t elapsed;};
static inline unsigned gtsCpWait94(const GtsCpIo94 *io,NativeAdrenoRing *ring,uint32_t fence,uint32_t *seen,GtsCpResult94 *r){
 const uint64_t begin=io->now(io->cookie);uint64_t previous=begin;
 for(unsigned i=0;i<2000;++i){
  ++r->polls;if(io->healthy(io->cookie))return 2;
  auto status=ring->wait(fence,nullptr,0,seen);
  if(status==NativeAdrenoRingFenceComplete)return 0;
  if(status!=NativeAdrenoRingFenceTimeout)return 3;
  uint64_t now=io->now(io->cookie);if(now<previous || now-begin>=200000)return 4;previous=now;
  if(io->idle(io->cookie))return 2;
 }return 4;
}
static inline unsigned gtsCpRun94(const GtsCpIo94 *io,NativeAdrenoRing *ring,NativeAdrenoCpInit *init,const GtsGpuView85 *v,size_t n,GtsCpResult94 *r){
 if(!r)return 1;*r={};
 if(!io || !ring || !init || !v || n!=11 || !io->healthy || !io->now || !io->idle || !io->ring.read32 || !io->ring.write32 || !io->ring.barrier || !io->cache.publish || !io->cache.acquire)return 1;
 if(!v[0].cpu || v[0].bytes!=0x13000 || v[0].iova!=0x100000 || !v[1].cpu || v[1].bytes!=0x8000 || v[1].iova!=0x200000 ||
    !v[2].cpu || v[2].bytes!=4096 || v[2].iova!=0x300000 || !v[3].cpu || v[3].bytes!=4096 || v[3].iova!=0x301000 ||
    !v[4].cpu || v[4].bytes!=4096 || v[4].iova!=0x302000)return 1;
 for(unsigned i=0;i<5;++i){const auto &b=v[i];uintptr_t a=reinterpret_cast<uintptr_t>(b.cpu);
  if((a&3) || (b.physical&4095) || !b.physical || b.physical>=(UINT64_C(1)<<36) || b.bytes>(UINT64_C(1)<<36)-b.physical || b.bytes>UINTPTR_MAX-a)return 1;
  for(unsigned j=0;j<i;++j){const auto &o=v[j];uintptr_t c=reinterpret_cast<uintptr_t>(o.cpu);if((a<c+o.bytes && c<a+b.bytes) || (b.physical<o.physical+o.bytes && o.physical<b.physical+b.bytes))return 1;}
 }
 r->phase=1;if(io->healthy(io->cookie) || ring->poisoned() || init->poisoned() || init->completed() || ring->submissions() || ring->outstanding() || ring->writePointer() || ring->readPointer())return 2;
 uint32_t value=0;const uint32_t stopped[]={0x808,0x806,0x807,0x38};for(auto at:stopped)if(io->ring.read32(io->ring.cookie,at,&value) || value)return 3;
 auto fence=static_cast<volatile uint32_t *>(v[2].cpu);auto scratch=static_cast<volatile uint32_t *>(v[4].cpu);
 if(fence[0] || fence[1] || fence[2] || fence[3] || scratch[0])return 3;
 const uint64_t begin=io->now(io->cookie);
 r->phase=2;
 // Match the reference A740 hw_init non-secure TSB window and RB ECO setting before any CP fetch.
 const uint32_t setup[]={0xf803,0xf800,0xf801,0xf802};
 for(auto at:setup){if(io->healthy(io->cookie) || io->ring.write32(io->ring.cookie,at,0) || io->ring.barrier(io->ring.cookie) || io->ring.read32(io->ring.cookie,at,&value) || value)return 4;}
 if(io->ring.read32(io->ring.cookie,0x8e28,&value))return 4;
 uint32_t eco=value|(1u<<11);
 if(io->ring.write32(io->ring.cookie,0x8e28,eco) || io->ring.barrier(io->ring.cookie) || io->ring.read32(io->ring.cookie,0x8e28,&value) || value!=eco)return 4;
 r->phase=3;
 size_t bytes=0;r->native=NativeAdrenoPwrupList::buildA740(io->ring.read32,io->ring.cookie,static_cast<uint8_t *>(v[3].cpu),v[3].bytes,&bytes);
 if(r->native || bytes!=144 || io->ring.barrier(io->ring.cookie))return 5;
 auto list=static_cast<volatile uint32_t *>(v[3].cpu);if(list[0] || list[1] || list[2] || list[3]!=0x1000)return 5;
 for(unsigned i=0;i<16;++i){if(io->ring.read32(io->ring.cookie,NativeAdrenoA740PwrupRegs[i],&value) || list[4+2*i]!=NativeAdrenoA740PwrupRegs[i] || list[5+2*i]!=value)return 5;}
 if(io->cache.publish(io->cache.cookie,list,v[3].bytes) || io->healthy(io->cookie))return 5;
 r->phase=4;r->started=1;
 if(io->ring.write32(io->ring.cookie,0x808,1) || io->ring.barrier(io->ring.cookie) || io->ring.read32(io->ring.cookie,0x808,&value) || value!=1)return 6;
 r->phase=5;const NativeAdrenoCpInitConfig config={v[0].iova,v[3].iova,1};
 r->native=init->run(&io->ring,ring,&config,&r->init_fence);if(r->native || r->init_fence!=1)return 7;
 if(gtsCpWait94(io,ring,r->init_fence,&r->init_seen,r))return 8;
 r->phase=6;
 scratch[0]=0;if(io->cache.publish(io->cache.cookie,scratch,v[4].bytes) || io->healthy(io->cookie))return 9;
 uint32_t words[4]={};if(AdrenoPM4Type7(0x3d,3,&words[0])!=AdrenoPM4Success)return 9;
 words[1]=uint32_t(v[4].iova);words[2]=0;words[3]=0x05e9a740;
 r->phase=7;r->native=ring->submit(words,4,&r->write_fence);if(r->native || r->write_fence!=2)return 10;
 if(gtsCpWait94(io,ring,r->write_fence,&r->write_seen,r))return 11;
 r->phase=8;
 if(io->cache.acquire(io->cache.cookie,scratch,v[4].bytes) || io->healthy(io->cookie))return 12;
 r->scratch=scratch[0];if(r->scratch!=0x05e9a740)return 12;
 const uint64_t now=io->now(io->cookie);if(now<begin)return 12;r->elapsed=now-begin;r->phase=9;return 0;
}
extern "C" unsigned gts_gpu_cp_run94(const GtsCpIo94 *,NativeAdrenoRing *,NativeAdrenoCpInit *,const GtsGpuView85 *,size_t,GtsCpResult94 *);
