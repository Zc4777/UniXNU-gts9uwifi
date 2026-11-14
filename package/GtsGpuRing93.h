// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
#include "NativeAdrenoRing.h"
#include "NativeAdrenoPwrup.h"
#include "NativeAdrenoPwrupRegs.h"
#include "GtsGpuStage85.h"
#include "GtsGpuLayout93Source.h"
struct GtsRingIo93 {NativeAdrenoRingIo ring;NativeAdrenoRingCache cache;void *cookie;int (*healthy)(void *);};
struct GtsRingResult93 {unsigned phase;int status;size_t pwrup_bytes;unsigned verified_pairs,verified_registers,zero_words;};
static inline unsigned gtsRingPrepare93(const GtsRingIo93 *io,NativeAdrenoRing *ring,const GtsGpuView85 *v,size_t n,GtsRingResult93 *r){
 if(!r)return 1;*r={};
 if(!io || !ring || !v || n!=11 || !io->healthy || !io->ring.read32 || !io->ring.write32 || !io->ring.barrier || !io->cache.publish || !io->cache.acquire)return 1;
 const unsigned selected[]={1,2,3};const uint64_t sizes[]={0x8000,0x1000,0x1000},iovas[]={0x200000,0x300000,0x301000};
 for(unsigned j=0;j<3;++j){const auto &b=v[selected[j]];
  if(!b.cpu || !b.physical || b.bytes!=sizes[j] || b.iova!=iovas[j] || (reinterpret_cast<uintptr_t>(b.cpu)&3) ||
     (b.physical&4095) || b.physical>=(UINT64_C(1)<<36) || b.bytes>(UINT64_C(1)<<36)-b.physical)return 1;
  uintptr_t a=reinterpret_cast<uintptr_t>(b.cpu);if(b.bytes>UINTPTR_MAX-a)return 1;
  for(unsigned k=0;k<j;++k){const auto &other=v[selected[k]];uintptr_t c=reinterpret_cast<uintptr_t>(other.cpu);
   if((a<c+other.bytes && c<a+b.bytes) || (b.physical<other.physical+other.bytes && other.physical<b.physical+b.bytes))return 1;
  }
 }
 r->phase=1;if(io->healthy(io->cookie))return 2;
 uint32_t value=0;const uint32_t halted[]={0x808,0x806,0x807,0x38};
 for(auto reg:halted)if(io->ring.read32(io->ring.cookie,reg,&value) || value)return 3;
 // All selected buffers must still be pristine; no commands or stale lock words can be reused.
 for(unsigned idx:selected){auto p=static_cast<volatile uint32_t *>(v[idx].cpu);for(size_t at=0;at<v[idx].bytes/4;++at)if(p[at])return 9;}
 r->phase=2;
 for(const auto &op:gtsLayoutWrites93){
  if(io->healthy(io->cookie) || io->ring.write32(io->ring.cookie,op[0],op[1]) || io->ring.barrier(io->ring.cookie) ||
   io->ring.read32(io->ring.cookie,op[0],&value) || value!=op[1])return 4;
  ++r->verified_registers;
 }
 r->phase=3;
 r->status=NativeAdrenoPwrupList::buildA740(io->ring.read32,io->ring.cookie,static_cast<uint8_t *>(v[3].cpu),v[3].bytes,&r->pwrup_bytes);
 if(r->status)return 5;
 if(r->pwrup_bytes!=144 || io->ring.barrier(io->ring.cookie))return 6;
 auto list=static_cast<volatile uint32_t *>(v[3].cpu);
 if(list[0] || list[1] || list[2] || list[3]!=0x1000)return 6;
 for(unsigned i=0;i<NATIVE_ADRENO_A740_PWRUP_COUNT;++i){uint32_t current=0;
  if(io->healthy(io->cookie) || io->ring.read32(io->ring.cookie,NativeAdrenoA740PwrupRegs[i],&current) ||
     list[4+2*i]!=NativeAdrenoA740PwrupRegs[i] || list[5+2*i]!=current)return 6;
  ++r->verified_pairs;
 }
 for(size_t at=r->pwrup_bytes/4;at<v[3].bytes/4;++at)if(list[at])return 6;
 if(io->cache.publish(io->cache.cookie,list,v[3].bytes))return 6;
 r->phase=4;
 r->status=ring->attach(&io->ring,&io->cache,v[1].cpu,v[1].bytes,v[1].iova,v[2].cpu,v[2].bytes,v[2].iova);
 if(r->status || ring->poisoned() || ring->submissions() || ring->readPointer() || ring->writePointer())return 7;
 if(io->ring.write32(io->ring.cookie,0xa98,uint32_t(v[2].iova+8)) || io->ring.write32(io->ring.cookie,0xa99,0) || io->ring.barrier(io->ring.cookie))return 8;
 const uint32_t regs[]={0x800,0x801,0x802,0x804,0x805,0x806,0x807,0x885,0xa98,0xa99,0x808,0x38};
 const uint32_t expected[]={0x200000,0,0x20c,0x300000,0,0,0,0,0x300008,0,0,0};
 for(unsigned i=0;i<12;++i){if(io->healthy(io->cookie) || io->ring.read32(io->ring.cookie,regs[i],&value) || value!=expected[i])return 8;++r->verified_registers;}
 const unsigned zeros[]={1,2};for(unsigned idx:zeros){auto p=static_cast<volatile uint32_t *>(v[idx].cpu);for(size_t at=0;at<v[idx].bytes/4;++at){if(p[at])return 9;++r->zero_words;}
  if(io->cache.publish(io->cache.cookie,p,v[idx].bytes))return 9;
 }
 if(io->healthy(io->cookie))return 2;r->phase=5;return 0;
}
extern "C" unsigned gts_gpu_ring_run93(const GtsRingIo93 *,NativeAdrenoRing *,const GtsGpuView85 *,size_t,GtsRingResult93 *);
