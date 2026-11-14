// SPDX-License-Identifier: BSD-2-Clause-Patent
#ifndef GTS_GMU_GX84_H
#define GTS_GMU_GX84_H
#include "ShengGmu.h"
#include "GtsGmuGx84Source.h"
#include "GtsGpuOperatingPoint163.h"
struct GtsGmuGxResult84 {unsigned phase,published,oob_attempted,ack_observed,gx_ready,poisoned,reset_verified,polls;AdrenoHfiStatus transport;uint32_t firmware_error,gx_before,gx_after,oob_before,oob_after,rbbm,gbif;uint64_t elapsed;};
static int gtsGxHealth84(ShengGmuDevice *d){
 uint32_t reset,hfi,ao,cm3;
 if(d->io.read32(d->io.cookie,ShengGmuCore,GTSGX84_RESET,&reset) || d->io.read32(d->io.cookie,ShengGmuCore,GTSGX84_HFI,&hfi) || d->io.read32(d->io.cookie,ShengGmuCore,GTSGX84_AO,&ao) || d->io.read32(d->io.cookie,ShengGmuCore,GTSGX84_INFO,&cm3))return -1;
 return reset || !(hfi&1) || (ao&0x29) || (cm3&0x800000)?-1:0;
}
static unsigned gtsGxStart84(ShengGmuDevice *d,const GtsGpuOperatingPoint163 &point,GtsGmuGxResult84 *r){
 if(!d || !r || !d->startup.completed || d->poisoned || d->hfi.poisoned || d->hfi.pending_header || !d->io.read32 || !d->io.write32 || !d->io.barrier || !d->services.now_us || !d->services.wait_us)return 1;
 *r={};r->phase=1;if(gtsGxHealth84(d))return 2;
 uint64_t begin,last,now;if(d->services.now_us(d->services.cookie,&begin))return 6;last=begin;
 uint32_t wire=0,payload[]={1,point.perf,point.bandwidth},out[16];size_t count=0;
 r->transport=AdrenoHfiSend(&d->hfi,30,payload,3,&wire);r->published=r->transport==AdrenoHfiSuccess || d->hfi.pending_header;
 unsigned status=0;
 if(r->transport!=AdrenoHfiSuccess){status=3;goto failed;}
 r->phase=2;
 for(unsigned i=0;i<500;++i){
  ++r->polls;
  if(d->services.now_us(d->services.cookie,&now) || now<last){status=6;goto failed;}last=now;r->elapsed=now-begin;if(r->elapsed>=50000){status=7;goto failed;}
  if(gtsGxHealth84(d)){status=2;goto failed;}
  r->transport=AdrenoHfiPoll(&d->hfi,out,16,&count,&r->firmware_error);
  if(r->transport==AdrenoHfiSuccess)break;
  if(r->transport!=AdrenoHfiEmpty){status=r->transport==AdrenoHfiFirmwareError?5:4;goto failed;}
  if(i==499){status=7;goto failed;}
  if(d->services.wait_us(d->services.cookie,100)){status=6;goto failed;}
 }
 r->phase=3;
 if(gtsGxHealth84(d) || d->io.read32(d->io.cookie,ShengGmuCore,GTSGX84_POWER,&r->gx_before) || d->io.read32(d->io.cookie,ShengGmuCore,GTSGX84_INFO,&r->oob_before)){status=2;goto failed;}
 // Clear only the OOB GPU_SET acknowledgement; preserve queue notifications and fatal evidence.
 if(d->io.write32(d->io.cookie,ShengGmuCore,GTSGX84_CLEAR,0x80000000) || d->io.barrier(d->io.cookie) || d->io.read32(d->io.cookie,ShengGmuCore,GTSGX84_INFO,&r->oob_after) || (r->oob_after&0x80000000)){status=8;goto failed;}
 if(d->services.now_us(d->services.cookie,&begin)){status=6;goto failed;}last=begin;
 r->oob_attempted=1;
 if(d->io.write32(d->io.cookie,ShengGmuCore,GTSGX84_SET,0x40000000) || d->io.barrier(d->io.cookie)){status=8;goto failed;}
 r->phase=4;
 for(unsigned i=0;i<100;++i){
  ++r->polls;if(d->services.now_us(d->services.cookie,&now) || now<last){status=6;goto failed;}last=now;if(now-begin>=10000){status=7;goto failed;}
  if(gtsGxHealth84(d) || d->io.read32(d->io.cookie,ShengGmuCore,GTSGX84_INFO,&r->oob_after) || d->io.read32(d->io.cookie,ShengGmuCore,GTSGX84_POWER,&r->gx_after)){status=2;goto failed;}
  if(r->oob_after&0x80000000)r->ack_observed=1;
  if(r->ack_observed && !(r->gx_after&3)){r->gx_ready=1;break;}
  if(i==99){status=7;goto failed;}
  if(d->services.wait_us(d->services.cookie,100)){status=6;goto failed;}
 }
 if(d->io.write32(d->io.cookie,ShengGmuCore,GTSGX84_CLEAR,0x80000000) || d->io.barrier(d->io.cookie)){status=8;goto failed;}
 r->phase=5;
 // OOB is retained and IFPC disabled. Recheck safe GMU-side power state before each GX access.
 for(unsigned i=0;i<2;++i){uint32_t power;
  if(gtsGxHealth84(d) || d->io.read32(d->io.cookie,ShengGmuCore,GTSGX84_POWER,&power) || (power&3)){status=2;goto failed;}
  if(d->io.read32(d->io.cookie,ShengGmuGpu,i?GTSGX84_GBIF:GTSGX84_RBBM,i?&r->gbif:&r->rbbm)){status=9;goto failed;}
 }
 r->phase=6;return 0;
failed:
 r->poisoned=1;d->poisoned=d->hfi.poisoned=1;
 if(!d->io.write32(d->io.cookie,ShengGmuCore,GTSGX84_RESET,1) && !d->io.barrier(d->io.cookie)){
  uint32_t reset;if(!d->io.read32(d->io.cookie,ShengGmuCore,GTSGX84_RESET,&reset) && reset==1)r->reset_verified=1;
 }
 return status;
}
#endif
