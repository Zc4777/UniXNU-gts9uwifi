// SPDX-License-Identifier: BSD-2-Clause-Patent
#ifndef GTS_GMU_STAGE76_H
#define GTS_GMU_STAGE76_H
#include "GtsGmuShared75.h"
#include "AdrenoFirmware.h"
#include "NativeAdrenoSha256.h"
#include "GtsGmuValidated76.h"
struct GtsGmuStageIo76 {void *cookie;int (*stopped)(void *);int (*barrier)(void *);void (*progress)(void *,unsigned);};
struct GtsGmuStageResult76 {unsigned phase,memory_changed,verified;uint64_t copied_bytes,checked_bytes;uint8_t readback_sha256[32];};
static bool gtsOverlap76(uint64_t a,uint64_t n,uint64_t b,uint64_t m){return a<b+m && b<a+n;}
// Only owned system RAM is touched. No TCM, MMIO, queue publication or reset release.
// Caller supplies original CPU views proven WC by the owning allocator, and real stopped-state checks.
static unsigned gtsStage76(const GtsGmuCpuPayload75 p[5],const GtsGmuValidated76 *validated,const GtsGmuStageIo76 *io,GtsGmuStageResult76 *out){
 if(!out)return 1;
 if(!p || !validated || !validated->firmware || validated->bytes!=66844 || !validated->blocks || validated->count!=15 || !io || !io->stopped || !io->barrier)return 1;
 const uint8_t *firmware=validated->firmware;const size_t firmwareBytes=validated->bytes;
 const AdrenoFirmwareBlock *blocks=validated->blocks;const size_t count=validated->count;
 const uint64_t sizes[]={0xffc000,0x4000,0x7000,0x4000,0x4000};
 const uint64_t iovas[]={0x4000,0x60000000,0x60400000,0x60004000,0x60008000};
 const uint64_t fw=(uintptr_t)firmware,result=(uintptr_t)out,proof=(uintptr_t)p,callbacks=(uintptr_t)io;
 const uint64_t descriptor=(uintptr_t)validated,plan=(uintptr_t)blocks;
 if(descriptor>UINTPTR_MAX-sizeof(*validated) || plan>UINTPTR_MAX-sizeof(*blocks)*count)return 1;
 if(fw>UINTPTR_MAX-firmwareBytes || result>UINTPTR_MAX-sizeof(*out) || proof>UINTPTR_MAX-sizeof(*p)*5 || callbacks>UINTPTR_MAX-sizeof(*io))return 1;
 for(unsigned i=0;i<5;++i){uint64_t v=(uintptr_t)p[i].cpu;
  if(!v || ((v|p[i].physical)&4095) || p[i].bytes!=sizes[i] || p[i].iova!=iovas[i] || v>UINTPTR_MAX-sizes[i] || !p[i].physical || p[i].physical>(UINT64_C(1)<<36)-sizes[i])return 2;
  if(gtsOverlap76(v,sizes[i],descriptor,sizeof(*validated)) || gtsOverlap76(v,sizes[i],plan,sizeof(*blocks)*count))return 2;
  if(gtsOverlap76(v,sizes[i],fw,firmwareBytes) || gtsOverlap76(v,sizes[i],result,sizeof(*out)) || gtsOverlap76(v,sizes[i],proof,sizeof(*p)*5) || gtsOverlap76(v,sizes[i],callbacks,sizeof(*io)))return 2;
  for(unsigned j=0;j<i;++j)if(gtsOverlap76(v,sizes[i],(uintptr_t)p[j].cpu,sizes[j]) || gtsOverlap76(p[i].physical,sizes[i],p[j].physical,sizes[j]))return 2;
 }
 *out={};out->phase=10;
 uint8_t digest[32];NativeAdrenoSha256::hash(firmware,firmwareBytes,digest);
 for(unsigned i=0;i<32;++i)if(digest[i]!=gtsExpectedSha76[i])return 31;
 out->phase=11;
 // Validate the retained canonical plan against the actual immutable image, with no second stack parser array.
 size_t at=0;
 for(size_t i=0;i<count;++i){
  const auto &b=blocks[i];if(at>firmwareBytes || firmwareBytes-at<16 || b.payload_offset!=at+16)return 32;
  auto le=[](const uint8_t *v){return uint32_t(v[0])|uint32_t(v[1])<<8|uint32_t(v[2])<<16|uint32_t(v[3])<<24;};
  if(b.address!=le(firmware+at) || b.bytes!=le(firmware+at+4) || b.type!=le(firmware+at+8) || b.value!=le(firmware+at+12) || b.bytes>firmwareBytes-at-16)return 32;
  uint32_t region=UINT32_MAX;
  if(b.bytes){
   if((b.address|b.bytes)&3)return 32;
   if(b.address<0x4000 && uint64_t(b.address)+b.bytes<=0x4000)region=1;
   else if(b.address>=0x4000 && uint64_t(b.address)+b.bytes<=0x1000000)region=2;
   else if(b.address>=0x10004000 && uint64_t(b.address)+b.bytes<=0x10008000)region=3;
   else return 32;
  }
  if(b.region_identifier!=region)return 32;at+=16+b.bytes;
 }
 if(at!=firmwareBytes)return 32;
 out->phase=12;
 const AdrenoFirmwareBlock *cache=nullptr;
 for(size_t i=0;i<count;++i)if(blocks[i].bytes && blocks[i].region_identifier==2){if(cache)return 33;cache=blocks+i;}
 if(!cache || ((cache->address|cache->bytes)&3) || cache->address<0x4000 || cache->address-0x4000+uint64_t(cache->bytes)>p[0].bytes)return 34;
 if(io->stopped(io->cookie))return 4;
 out->phase=1;out->memory_changed=1;
 for(unsigned i=0;i<5;++i){if(io->progress)io->progress(io->cookie,10+i);auto cpu=static_cast<volatile uint32_t *>(p[i].cpu);for(size_t j=0;j<p[i].bytes/4;++j)cpu[j]=0;}
 auto cpu=static_cast<volatile uint32_t *>(p[0].cpu);
 for(size_t i=0;i<cache->bytes;i+=4){const auto b=firmware+cache->payload_offset+i;cpu[(cache->address-0x4000+i)/4]=uint32_t(b[0])|uint32_t(b[1])<<8|uint32_t(b[2])<<16|uint32_t(b[3])<<24;}
 out->copied_bytes=cache->bytes;out->phase=2;
 if(io->barrier(io->cookie) || io->stopped(io->cookie))return 4;
 for(unsigned i=0;i<5;++i){if(io->progress)io->progress(io->cookie,20+i);auto view=static_cast<volatile const uint32_t *>(p[i].cpu);
  for(size_t j=0;j<p[i].bytes;j+=4){uint32_t expected=0;
   if(i==0 && j>=cache->address-0x4000 && j<cache->address-0x4000+cache->bytes){const auto b=firmware+cache->payload_offset+j-(cache->address-0x4000);expected=uint32_t(b[0])|uint32_t(b[1])<<8|uint32_t(b[2])<<16|uint32_t(b[3])<<24;}
   if(view[j/4]!=expected)return 5;out->checked_bytes+=4;
  }
 }
 NativeAdrenoSha256::hash(static_cast<const uint8_t *>(p[0].cpu)+cache->address-0x4000,cache->bytes,out->readback_sha256);
 NativeAdrenoSha256::hash(firmware+cache->payload_offset,cache->bytes,digest);
 for(unsigned i=0;i<32;++i)if(out->readback_sha256[i]!=digest[i])return 5;
 if(io->barrier(io->cookie) || io->stopped(io->cookie))return 4;
 out->phase=3;out->verified=1;return 0;
}
#endif
