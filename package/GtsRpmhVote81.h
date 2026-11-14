// SPDX-License-Identifier: BSD-2-Clause-Patent
#ifndef GTS_RPMH_VOTE81_H
#define GTS_RPMH_VOTE81_H
#include "GtsRpmhStage80.h"
struct GtsRpmhVoteIo81 {GtsRpmhStageIo80 io;int (*now)(void *,uint64_t *);int (*wait)(void *,unsigned);};
struct GtsRpmhVoteResult81 {unsigned phase,writes,trigger_attempted,completed,cleaned,poisoned,polls;uint32_t irq,commands[2],response[2];uint64_t elapsed;};
static bool gtsRpmhVoteAllowed81(uint32_t o){return gtsRpmhScratchAllowed80(o) || o==0x1264 || o==0x126c || o==0xd08;}
// One serialized ACTIVE_ONLY transaction in TCS2. IRQ2 remains masked: completion is polled.
// Exact device-confirmed controller, no wake/sleep/IRQ-enable writes, no controller reset or replay.
// Failure after trigger retains the whole transaction unchanged; completion/cleanup never inferred.
static unsigned gtsRpmhVote81(const GtsRpmhVoteIo81 *v,const GtsRpmhRequest80 req[2],GtsRpmhVoteResult81 *r){
 (void)&gtsRpmhStage80; // Shared guard/types come from the already-tested disabled-stage header.
 if(!v || !req || !r || !v->io.read || !v->io.write || !v->io.barrier || !v->now || !v->wait)return 1;
 if(!req[0].address || !req[1].address || req[0].address==req[1].address || ((req[0].address|req[1].address)&3))return 1;
 for(unsigned i=0;i<2;++i)if(((req[i].address>>16)&7)!=3 || req[i].corner<7 || req[i].corner>15)return 1;
 *r={};auto io=&v->io;r->phase=1;if(gtsRpmhIdle80(io))return 2;
 uint32_t old[6];for(unsigned i=0;i<6;++i)if(io->read(io->cookie,gtsRpmhScratchOffsets80[i],&old[i]))return 3;
 uint64_t start,last;if(v->now(io->cookie,&start))return 4;last=start;
 auto wr=[&](uint32_t at,uint32_t value){++r->writes;return io->write(io->cookie,at,value);};
 auto sync=[&](uint32_t at,uint32_t value){uint32_t got;return wr(at,value) || io->barrier(io->cookie) || io->read(io->cookie,at,&got) || got!=value;};
 const uint32_t fields[]={0x10108,req[0].address,req[0].corner,0x10108,req[1].address,req[1].corner};
 r->phase=2;r->poisoned=1;
 for(unsigned i=0;i<6;++i)if(gtsRpmhIdle80(io) || sync(gtsRpmhScratchOffsets80[i],fields[i]))return 5;
 // The original guard required IRQ_STATUS=0. Clear only our completion latch and prove it remains clear.
 uint32_t irq;if(wr(0xd08,4) || io->barrier(io->cookie) || io->read(io->cookie,0xd04,&irq) || irq)return 5;
 // A masked IRQ latch may stay zero. Prove both command slots lack old completion evidence first.
 for(unsigned c=0;c<2;++c){uint32_t before;
  if(io->read(io->cookie,0x1280+24*c,&before))return 3;
  r->commands[c]=before;if(before&0x10100)return 10;
 }
 if(gtsRpmhIdle80(io) || sync(0x126c,3))return 5;
 if(sync(0x1264,0x10000))return 5;
 r->phase=3;r->trigger_attempted=1;
 if(wr(0x1264,0x1010000) || io->barrier(io->cookie))return 6;
 for(unsigned i=0;i<500;++i){
  ++r->polls;uint64_t now;if(v->now(io->cookie,&now) || now<last)return 4;last=now;r->elapsed=now-start;if(r->elapsed>=50000)return 7;
  uint32_t id,config,mask,control,enable;
  if(io->read(io->cookie,0,&id) || io->read(io->cookie,12,&config) || io->read(io->cookie,0xd00,&mask) || io->read(io->cookie,0x1264,&control) || io->read(io->cookie,0x126c,&enable) || io->read(io->cookie,0xd04,&r->irq))return 3;
  if(id!=0x30000 || config!=0x800c8104 || mask!=1 || control!=0x1010000 || enable!=3 || (r->irq&~4u))return 2;
  uint32_t status;if(io->read(io->cookie,0x1268,&status))return 3;
  for(unsigned c=0;c<2;++c)if(io->read(io->cookie,0x1280+24*c,&r->commands[c]) || io->read(io->cookie,0x1284+24*c,&r->response[c]))return 3;
  const bool both=(r->commands[0]&0x10100)==0x10100 && (r->commands[1]&0x10100)==0x10100;
  if(both && status==1){r->completed=1;break;}
  if((r->irq&4) && (!both || status!=1))return 8;
  if(v->wait(io->cookie,100))return 4;
 }
 if(!r->completed)return 7;
 r->phase=4;
 // Trigger must be cleared before mode enable, exactly the hardware-defined order.
 if(sync(0x1264,0x10000) || sync(0x1264,0) || sync(0x126c,0) || wr(0xd08,4) || io->barrier(io->cookie) || gtsRpmhIdle80(io))return 9;
 for(unsigned i=0;i<6;++i)if(gtsRpmhIdle80(io) || sync(gtsRpmhScratchOffsets80[i],old[i]))return 9;
 if(gtsRpmhIdle80(io))return 9;
 r->phase=5;r->cleaned=1;r->poisoned=0;return 0;
}
#endif
