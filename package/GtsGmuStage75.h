// SPDX-License-Identifier: BSD-2-Clause-Patent
#ifndef GTS_GMU_STAGE75_H
#define GTS_GMU_STAGE75_H
#include "GtsGmuShared75.h"
#include "AdrenoFirmware.h"
#include "NativeAdrenoSha256.h"
#include "GtsGmuFirmware74.h"
struct GtsGmuStageIo75 {void *cookie;int (*stopped)(void *);int (*barrier)(void *);void (*progress)(void *,unsigned);};
struct GtsGmuStageResult75 {unsigned phase,memory_changed,verified;uint64_t copied_bytes,checked_bytes;uint8_t readback_sha256[32];};
static bool gtsOverlap75(uint64_t a,uint64_t n,uint64_t b,uint64_t m){return a<b+m && b<a+n;}
// Only owned system RAM is touched. No TCM, MMIO, queue publication or reset release.
// Caller supplies original CPU views proven WC by the owning allocator, and real stopped-state checks.
static unsigned gtsStage75(const GtsGmuCpuPayload75 p[5],const uint8_t *firmware,size_t firmwareBytes,const GtsGmuStageIo75 *io,GtsGmuStageResult75 *out){
 if(!out)return 1;
 if(!p || !firmware || firmwareBytes!=sizeof(gtsGmuFirmware74) || !io || !io->stopped || !io->barrier)return 1;
 const uint64_t sizes[]={0xffc000,0x4000,0x7000,0x4000,0x4000};
 const uint64_t iovas[]={0x4000,0x60000000,0x60400000,0x60004000,0x60008000};
 const uint64_t fw=(uintptr_t)firmware,result=(uintptr_t)out,proof=(uintptr_t)p,callbacks=(uintptr_t)io;
 if(fw>UINTPTR_MAX-firmwareBytes || result>UINTPTR_MAX-sizeof(*out) || proof>UINTPTR_MAX-sizeof(*p)*5 || callbacks>UINTPTR_MAX-sizeof(*io))return 1;
 for(unsigned i=0;i<5;++i){uint64_t v=(uintptr_t)p[i].cpu;
  if(!v || ((v|p[i].physical)&4095) || p[i].bytes!=sizes[i] || p[i].iova!=iovas[i] || v>UINTPTR_MAX-sizes[i] || !p[i].physical || p[i].physical>(UINT64_C(1)<<36)-sizes[i])return 2;
  if(gtsOverlap75(v,sizes[i],fw,firmwareBytes) || gtsOverlap75(v,sizes[i],result,sizeof(*out)) || gtsOverlap75(v,sizes[i],proof,sizeof(*p)*5) || gtsOverlap75(v,sizes[i],callbacks,sizeof(*io)))return 2;
  for(unsigned j=0;j<i;++j)if(gtsOverlap75(v,sizes[i],(uintptr_t)p[j].cpu,sizes[j]) || gtsOverlap75(p[i].physical,sizes[i],p[j].physical,sizes[j]))return 2;
 }
 uint8_t digest[32];NativeAdrenoSha256::hash(firmware,firmwareBytes,digest);
 for(unsigned i=0;i<32;++i)if(digest[i]!=gtsGmuExpectedSha74[i])return 3;
 const AdrenoFirmwareRegion regions[]={{0,0x4000,1},{0x4000,0xffc000,2},{0x10004000,0x4000,3}};
 AdrenoFirmwareBlock blocks[32];size_t count=0;
 if(AdrenoFirmwarePlanGmu(firmware,firmwareBytes,regions,3,blocks,32,&count) || count!=15)return 3;
 const AdrenoFirmwareBlock *cache=nullptr;
 for(size_t i=0;i<count;++i)if(blocks[i].bytes && blocks[i].region_identifier==2){if(cache)return 3;cache=blocks+i;}
 if(!cache || ((cache->address|cache->bytes)&3) || cache->address<0x4000 || cache->address-0x4000+uint64_t(cache->bytes)>p[0].bytes)return 3;
 *out={};if(io->stopped(io->cookie))return 4;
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
