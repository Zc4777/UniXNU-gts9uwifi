// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
#include <stdint.h>
#include <stddef.h>
// PCI BAR sizing with decoding and bus mastering disabled by the caller.
struct GtsWifiBar177 {uint32_t address,size,flags;};
static inline bool gtsWifiBar177(uint32_t mask,GtsWifiBar177 *out) {
 if(!out)return false;*out={};
 unsigned type=(mask>>1)&3;
 if((mask&1) || (type!=0 && type!=2))return false;
 uint32_t size=~(mask&~15u)+1;
 if(size<0x1000 || size>0x200000 || (size&(size-1)))return false;
 uint64_t first=(0x60300000ull+size-1)&~uint64_t(size-1);
 if(first+size>0x64000000ull)return false;
 *out={uint32_t(first),size,mask&15};return true;
}
// Read-only SID match, including masked routes. Never treat a masked match as
// a free exact SID or repurpose a disabled bank with retained translation roots.
static inline bool gtsWifiSid177(uint32_t smr,uint16_t sid) {
 return (smr&0x80000000u) && !((sid^(smr&0xffff))&~((smr>>16)&0x7fff)&0xffff);
}
