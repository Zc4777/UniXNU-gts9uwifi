// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
#include <stdint.h>
#include <stddef.h>
#include "NativeAdrenoSha256.h"
struct GtsGpuFirmwareResult86 {unsigned phase,verified;size_t decoded;uint8_t digest[32];size_t bad_character;uint32_t observed_pair;};
static inline bool gtsGpuDigest86(const uint8_t actual[32],const uint8_t expected[32]){
 // Match the proven GMU byte checks; volatile reads keep this independent of libc folding.
 const volatile uint8_t *a=actual,*b=expected;unsigned different=0;
 for(unsigned i=0;i<32;++i)different|=a[i]^b[i];return !different;
}
static inline int gtsGpuHex86(char c){return c>='0' && c<='9'?c-'0':c>='a' && c<='f'?c-'a'+10:-1;}
static inline unsigned gtsGpuDecode86(const char *encoded,size_t characters,size_t bytes,const uint8_t expected[32],
 uint8_t *out,size_t capacity,GtsGpuFirmwareResult86 *r){
 if(!r)return 1;*r={};
 if(!encoded || !expected || !out || bytes<8 || (bytes&3) || bytes>0x13004 || characters!=bytes*2 || capacity<bytes)return 1;
 const uintptr_t a=reinterpret_cast<uintptr_t>(encoded),b=reinterpret_cast<uintptr_t>(out),e=reinterpret_cast<uintptr_t>(expected);
 if(characters>UINTPTR_MAX-a || bytes>UINTPTR_MAX-b || 32>UINTPTR_MAX-e ||
    (a<b+bytes && b<a+characters) || (e<b+bytes && b<e+32))return 1;
 r->phase=1;
 for(size_t i=0;i<bytes;++i){int hi=gtsGpuHex86(encoded[2*i]),lo=gtsGpuHex86(encoded[2*i+1]);
  if(hi<0 || lo<0){r->bad_character=2*i;r->observed_pair=(uint32_t(uint8_t(encoded[2*i]))<<8)|uint8_t(encoded[2*i+1]);return 2;}out[i]=uint8_t(hi*16+lo);++r->decoded;
 }
 r->phase=2;NativeAdrenoSha256::hash(out,bytes,r->digest);
 if(!gtsGpuDigest86(r->digest,expected))return 3;
 r->phase=3;r->verified=1;return 0;
}

extern "C" unsigned gts_gpu_decode86(const char *,size_t,size_t,const uint8_t *,uint8_t *,size_t,GtsGpuFirmwareResult86 *);
