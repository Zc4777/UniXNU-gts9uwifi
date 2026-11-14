// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
#include <stdint.h>
#include <stddef.h>
#include "GtsWifiPreflight177.h"
struct GtsWifiLease178 {
 uint32_t cr0,id0,id1,id2,smr,s2cr;unsigned slot,bank,asid;size_t gr1,cb;
};
template<class R32,class R64> int gtsWifiLease178(R32 r,R64 q,GtsWifiLease178 *v) {
 if(!v)return -1;*v={};v->cr0=r(0);v->id0=r(0x20);v->id1=r(0x24);v->id2=r(0x28);
 if((v->cr0&0x407)!=0x406 || (v->id0&(1u<<8)) || !(v->id0&(1u<<27)) || r(0x48))return -2;
 unsigned slots=v->id0&255,banks=v->id1&255,s2=(v->id1>>16)&255;
 size_t pages=size_t(1)<<(((v->id1>>28)&7)+1);v->gr1=(v->id1>>31)?65536:4096;
 if(!slots || !banks || banks>128 || s2>banks || banks>pages || 2*pages*v->gr1>0x100000)return -3;
 bool used[128]={};uint16_t asids[256]={};v->slot=slots;v->bank=banks;
 for(unsigned i=0;i<slots;++i){uint32_t m=r(0x800+4*i),s=r(0xc00+4*i);
  if(gtsWifiSid177(m,0x1401))return -4;
  if((m&0x80000000u) && !(s&0x30000) && (s&255)<banks)used[s&255]=true;
  if(v->slot==slots && !m && s==0x20000){v->slot=i;v->smr=m;v->s2cr=s;}
 }
 for(unsigned i=s2;i<banks;++i){size_t b=(pages+i)*v->gr1;uint64_t t0=q(b+0x20),t1=q(b+0x28);
  asids[2*i]=uint16_t(t0>>48);asids[2*i+1]=uint16_t(t1>>48);
  // SM8550 context IRQs for banks 0..21 are consecutive SPIs 97..118.
  // Restrict discovery to this verified range; no guessed high-bank IRQ.
  if(v->bank==banks && i<22 && !used[i] && !(r(b)&1) && !t0 && !t1 && !(r(b+0x58)&0xc00001fe))v->bank=i;
 }
 if(v->slot==slots || v->bank==banks)return -5;
 for(v->asid=256;v->asid<65536;++v->asid){bool found=false;for(unsigned i=0;i<2*banks;++i)found|=asids[i]==v->asid;if(!found)break;}
 if(v->asid==65536)return -6;v->cb=(pages+v->bank)*v->gr1;return 0;
}
static inline bool gtsWifiWrite178(const GtsWifiLease178 &v,size_t o,bool wide=false) {
 if(wide)return o==v.cb+0x20 || o==v.cb+0x28;
 if(o==0x800+4*v.slot || o==0xc00+4*v.slot || o==v.gr1+4*v.bank || o==v.gr1+0x800+4*v.bank)return true;
 constexpr unsigned fields[]={0,0x10,0x30,0x38,0x3c,0x58,0x610,0x618,0x7f0};
 for(unsigned f:fields)if(o==v.cb+f)return true;
 return false;
}
static inline bool gtsWifiDmaRange178(uint64_t bus,size_t n) {
 return n && bus>=0x10000000ull && n<=(128u<<20) && bus-0x10000000ull<=(128u<<20)-n;
}
