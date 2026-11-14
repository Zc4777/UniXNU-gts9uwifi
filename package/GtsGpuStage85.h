// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "NativeAdrenoSha256.h"
#include "GtsGpuFirmware86.h"
struct GtsGpuView85 {void *cpu;uint64_t physical,bytes,iova;};
struct GtsGpuStageResult85 {unsigned phase,hash,verified;size_t copied,checked;uint8_t digest[32];};
// SQE is data in an owned NC allocation, never a CPU executable mapping.
// Linux adreno_fw_create_bo excludes the first dword. No CP register is written here.
static inline unsigned gtsGpuStage85(const uint8_t *image,size_t n,const uint8_t expected[32],
 const GtsGpuView85 &view,int (*healthy)(void *),void *cookie,GtsGpuStageResult85 *r){
 if(!r)return 1;*r={};
 if(!image || !expected || n<8 || (n&3) || !view.cpu || !view.physical || !view.iova ||
    (view.physical&4095) || (view.iova&4095) || (uintptr_t(view.cpu)&3) || !view.bytes || (view.bytes&4095) ||
    n-4>view.bytes || view.bytes>0x13000 || view.physical>=(UINT64_C(1)<<36) ||
    view.bytes>(UINT64_C(1)<<36)-view.physical || !healthy)return 1;
 const uintptr_t a=reinterpret_cast<uintptr_t>(image),b=reinterpret_cast<uintptr_t>(view.cpu);
 if(n>UINTPTR_MAX-a || view.bytes>UINTPTR_MAX-b || (a<b+view.bytes && b<a+n))return 1;
 r->phase=1;NativeAdrenoSha256::hash(image,n,r->digest);
 if(!gtsGpuDigest86(r->digest,expected))return 2;r->hash=1;
 if(healthy(cookie))return 3;
 volatile uint32_t *out=static_cast<volatile uint32_t *>(view.cpu);
 r->phase=2;
 for(size_t at=4;at<n;at+=4){
  if(!(at&4095) && healthy(cookie))return 3;
  uint32_t v;memcpy(&v,image+at,4);out[(at-4)/4]=v;r->copied+=4;
 }
 __asm__ volatile("dsb sy":::"memory");r->phase=3;
 for(size_t at=0;at<view.bytes;at+=4){
  if(!(at&4095) && healthy(cookie))return 3;
  uint32_t v=0;if(at<n-4)memcpy(&v,image+4+at,4);
  if(out[at/4]!=v)return 4;r->checked+=4;
 }
 __asm__ volatile("dsb sy":::"memory");if(healthy(cookie))return 3;
 r->verified=1;r->phase=4;return 0;
}

extern "C" unsigned gts_gpu_stage86(const uint8_t *,size_t,const uint8_t *,const GtsGpuView85 &,int (*)(void *),void *,GtsGpuStageResult85 *);
