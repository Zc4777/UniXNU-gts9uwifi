// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
#include "NativeAdrenoTimer.h"
struct GtsClockIo106 {NativeAdrenoTimeIo cp,gmu;void *cookie;uint64_t (*now)(void *);int (*idle)(void *);int (*healthy)(void *);};
struct GtsClockResult106 {unsigned phase,samples;IOReturn native;uint64_t first_cp,last_cp,first_gmu,last_gmu,cpu_us;};
static inline unsigned gtsClockPrepare106(const GtsClockIo106 *io,NativeAdrenoTimer *cp,NativeAdrenoTimer *gmu,GtsClockResult106 *r){
 if(!r)return 1;*r={};
 if(!io || !cp || !gmu || cp==gmu || !io->cp.read32 || !io->gmu.read32 || !io->now || !io->idle || !io->healthy)return 1;
 r->phase=1;if(io->healthy(io->cookie))return 2;
 r->native=cp->attach(&io->cp,NativeAdrenoTimeCp);if(r->native)return 3;
 r->native=gmu->attach(&io->gmu,NativeAdrenoTimeGmu);if(r->native)return 3;
 const uint64_t begin=io->now(io->cookie);uint64_t previous=begin;
 r->phase=2;
 for(unsigned i=0;i<4;++i){
  if(io->healthy(io->cookie))return 2;
  uint64_t a=0,b=0;r->native=cp->read(&a);if(r->native)return 4;r->native=gmu->read(&b);if(r->native)return 4;
  const uint64_t now=io->now(io->cookie);
  if(now<previous || !a || !b || (i && (a<=r->last_cp || b<=r->last_gmu)))return 5;
  if(!i){r->first_cp=a;r->first_gmu=b;}
  r->last_cp=a;r->last_gmu=b;r->cpu_us=now-begin;previous=now;++r->samples;
  if(i!=3 && io->idle(io->cookie))return 2;
 }
 if(!r->cpu_us || io->healthy(io->cookie))return 5;
 r->phase=3;return 0;
}
