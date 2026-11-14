// SPDX-License-Identifier: BSD-2-Clause-Patent
#ifndef GTS_RPMH_INSPECT79_H
#define GTS_RPMH_INSPECT79_H
#include <stdint.h>
#include <stddef.h>
#include "GtsRpmh79Source.h"
struct GtsRpmhIo79 {void *cookie;int (*read)(void *,uint32_t,uint32_t *);int (*barrier)(void *);};
struct GtsRpmhCommand79 {uint32_t msg,address,data,status,response;};
struct GtsRpmhTcs79 {uint32_t control,status,enable,wait;GtsRpmhCommand79 commands[16];};
struct GtsRpmhSnapshot79 {uint32_t id,config,solver,irq_enable,irq_status;unsigned major,minor,max_tcs,ncpt;GtsRpmhTcs79 tcs[7];};
// Exact stock DRV-2 geometry. No write interface, IRQ ownership, triggers or state changes.
static unsigned gtsRpmhInspect79(const GtsRpmhIo79 *io,GtsRpmhSnapshot79 *out){
 if(!io || !io->read || !io->barrier || !out)return 1;
 *out={};
 if(io->barrier(io->cookie) || io->read(io->cookie,0,&out->id) || io->read(io->cookie,12,&out->config) || io->read(io->cookie,4,&out->solver))return 2;
 out->major=(out->id>>16)&255;out->minor=(out->id>>8)&255;
 const uint32_t *reg=nullptr;
 if(out->major==2 && out->minor>=7)reg=gtsRpmhRegisters27;
 else if(out->major==3)reg=gtsRpmhRegisters30;
 else return 3;
 out->max_tcs=(out->config>>(6*GTS_RPMH_DRV79))&63;out->ncpt=(out->config>>27)&31;
 if(out->max_tcs<7 || out->max_tcs>32 || !out->ncpt || out->ncpt>16)return 4;
 if(io->read(io->cookie,GTS_RPMH_TCS79,&out->irq_enable) || io->read(io->cookie,GTS_RPMH_TCS79+4,&out->irq_status))return 2;
 for(unsigned t=0;t<7;++t){const uint32_t base=GTS_RPMH_TCS79+t*672;auto &v=out->tcs[t];
  if(io->read(io->cookie,base+reg[1],&v.control) || io->read(io->cookie,base+reg[2],&v.status) || io->read(io->cookie,base+reg[3],&v.enable) || io->read(io->cookie,base+reg[0],&v.wait))return 2;
  if(v.enable>>out->ncpt || v.wait>>out->ncpt)return 5;
  for(unsigned c=0;c<out->ncpt;++c){auto &cmd=v.commands[c];uint32_t at=base+reg[4]*c;
   if(io->read(io->cookie,at+reg[5],&cmd.msg) || io->read(io->cookie,at+reg[6],&cmd.address) || io->read(io->cookie,at+reg[7],&cmd.data) || io->read(io->cookie,at+reg[8],&cmd.status) || io->read(io->cookie,at+reg[9],&cmd.response))return 2;
  }
 }
 if(io->barrier(io->cookie))return 2;
 uint32_t id,config;if(io->read(io->cookie,0,&id) || io->read(io->cookie,12,&config))return 2;
 return id==out->id && config==out->config?0:6;
}
#endif
