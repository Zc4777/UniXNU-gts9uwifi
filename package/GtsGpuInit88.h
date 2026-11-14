// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
#include <stdint.h>
#include <stddef.h>
struct GtsGpuInitOp88 {unsigned window;uint32_t offset,value;};
struct GtsGpuInitIo88 {void *cookie;int (*read)(void *,unsigned,uint32_t,uint32_t *);int (*write)(void *,unsigned,uint32_t,uint32_t);int (*healthy)(void *);};
struct GtsGpuInitResult88 {unsigned phase,writes,verified,index;uint32_t offset,expected,observed;};
// No CP start, ring publication, secure calls or work submission in this preparation stage.
static inline unsigned gtsGpuInit88(const GtsGpuInitIo88 *io,const GtsGpuInitOp88 *ops,size_t count,GtsGpuInitResult88 *r){
 if(!r)return 1;*r={};
 if(!io || !io->read || !io->write || !io->healthy || !ops || !count || count>256)return 1;
 // Validate the entire plan before any write; immutable board plan defines exact allowed registers.
 for(size_t i=0;i<count;++i)if(ops[i].window>1 || (ops[i].offset&3) || ops[i].offset>=(ops[i].window?0x40000u:0x35000u))return 1;
 if(count!=130 || ops[6].window!=1 || ops[6].offset!=0x2c0 || ops[60].window!=1 ||
    ops[60].offset!=0x2b8 || ops[60].value!=0)return 1;
 for(size_t i=3;i<61;++i)if(ops[i].value)return 1;
 r->phase=1;if(io->healthy(io->cookie))return 2;
 // Interrupt delivery stays masked; SQE and ring pointers must remain untouched.
 uint32_t v=0;
 if(io->read(io->cookie,1,0x2020,&v) || (v&1))return 3; // CP_SQE_CNTL
 if(io->read(io->cookie,1,0x2018,&v) || v)return 3; // CP_RB_RPTR
 if(io->read(io->cookie,1,0x201c,&v) || v)return 3; // CP_RB_WPTR
 r->phase=2;
 // Bring-up uses a6xx_set_hwcg(false): automatic gates disabled, full zero table plus master commit before readback.
 // Do not classify an intermediate shadow/clock observation as a failed configuration.

 for(size_t begin=0;begin<count;){
  const size_t end=begin==6?61:begin+1;
  for(size_t i=begin;i<end;++i){
   r->index=unsigned(i);r->offset=ops[i].offset;r->expected=ops[i].value;r->observed=0;
   if(io->healthy(io->cookie))return 2;
   ++r->writes;if(io->write(io->cookie,ops[i].window,ops[i].offset,ops[i].value))return 4;
   if(io->healthy(io->cookie))return 2;
  }
  for(size_t i=begin;i<end;++i){
   r->index=unsigned(i);r->offset=ops[i].offset;r->expected=ops[i].value;r->observed=0;
   if(io->healthy(io->cookie))return 2;
   if(io->read(io->cookie,ops[i].window,ops[i].offset,&r->observed))return 5;
   if(r->observed!=r->expected)return 6;++r->verified;
  }
  begin=end;
 }
 r->phase=3;
 if(io->healthy(io->cookie))return 2;
 const uint32_t finalOffsets[]={0x2020u,0x2018u,0x201cu,0xe0u};for(uint32_t at:finalOffsets){
  if(io->read(io->cookie,1,at,&v) || v)return 7;
 }
 r->phase=4;return 0;
}
extern "C" unsigned gts_gpu_init_run88(const GtsGpuInitIo88 *,const GtsGpuInitOp88 *,size_t,GtsGpuInitResult88 *);
