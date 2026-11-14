// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
#include "GtsGpuPower68.h"
// SM8550 GMU clock facts: gpucc-sm8550.c, gcc-sm8550.c, clk-alpha-pll.c,
// clk-rcg2.c, clk-branch.c and sm8550.dtsi. Uses the tested v68 CX/SMMU prerequisites.
// Only PLL1 (440 MHz), GMU (220 MHz), hub (200 MHz) and their clock gates change.
// PLL0, GX, SMMU mappings, GMU reset/firmware and GPU command registers stay untouched.
enum { GGC70_VOTE=3,GGC70_GMU=4,GGC70_RSCC=5,GGC70_MISC=6,GGC70_WINDOWS=7 };
struct GgcResult71 {
 unsigned step,error,ready,writes,lockPolls,hubPolls,gmuPolls;
 uint32_t voteBefore,voteAfter,pllBefore,pllMode,pllOp,pllL,pllAlpha,pllUser;
 uint32_t hubBefore,gmuBefore,hubCfg,gmuCfg,gmuClockBefore;
 uint32_t ahb,gmu,cxo,hub,demet,axi,memnoc,pllConfig;
 unsigned stateObserved;uint32_t resetBefore,hfiBefore,busyBefore,retentionBefore;
};
static inline int ggcWriteAllowed71(unsigned w,uint32_t o){
 if(w==GG68_GCC)return o==4 || o==0x10 || o==0x18 || o==0x154;
 if(w==GGC70_VOTE)return o==0;
 if(w!=GG68_CC)return 0;
 switch(o){
 case 0x9108:case 0x911c:case 0x7000: // v68 prerequisites
 case 0x1000:case 0x1004:case 0x1010:case 0x1014:case 0x1018:case 0x101c:
 case 0x1020:case 0x1024:case 0x1028:case 0x1030:case 0x1034:case 0x1038:
 case 0x93ec:case 0x93f0:case 0x9318:case 0x931c:
 case 0x9004:case 0x900c:case 0x913c:case 0x9144:case 0x9148:return 1;
 default:return 0;
 }
}
static inline int ggcRead71(const struct GgIo68 *io,struct GgcResult71 *r,unsigned w,uint32_t o,uint32_t *v){
 if(io->read(io->cookie,w,o,v)){r->error=2;return -1;}return 0;
}
static inline int ggcWrite71(const struct GgIo68 *io,struct GgcResult71 *r,unsigned w,uint32_t o,uint32_t v){
 if(!ggcWriteAllowed71(w,o) || io->write(io->cookie,w,o,v)){r->error=3;return -1;}++r->writes;return 0;
}
// Poll bounds are microseconds with 1us delay; every MMIO failure stops immediately.
static inline int ggcPoll71(const struct GgIo68 *io,struct GgcResult71 *r,unsigned w,uint32_t o,uint32_t mask,uint32_t target,unsigned limit,uint32_t *v,unsigned *polls,unsigned error){
 for(unsigned i=0;i<=limit;++i){if(ggcRead71(io,r,w,o,v))return -1;if(polls)++*polls;
  if((*v&mask)==target)return 0;if(i<limit)io->delay(io->cookie,1);}
 r->error=error;return -1;
}
static inline int ggcRcg71(const struct GgIo68 *io,struct GgcResult71 *r,uint32_t o,uint32_t value,uint32_t *after,unsigned *polls){
 uint32_t cmd=0,cfg=0;
 if(ggcRead71(io,r,GG68_CC,o,&cmd))return -1;
 if(cmd&3){r->error=7;return -1;} // Do not take over an active update or someone else's force vote.
 if(ggcWrite71(io,r,GG68_CC,o,cmd|2) || ggcPoll71(io,r,GG68_CC,o,0x80000000u,0,500,&cmd,polls,8))return -1;
 if(ggcRead71(io,r,GG68_CC,o+4,&cfg))return -1;
 const uint32_t mask=0x1fu|(7u<<8)|(3u<<12)|(1u<<20);
 if(ggcWrite71(io,r,GG68_CC,o+4,(cfg&~mask)|value) || ggcWrite71(io,r,GG68_CC,o,cmd|1) ||
  ggcPoll71(io,r,GG68_CC,o,1,0,500,&cmd,polls,9))return -1;
 if(ggcWrite71(io,r,GG68_CC,o,cmd&~2u) || ggcRead71(io,r,GG68_CC,o+4,after))return -1;
 if((*after&mask)!=value){r->error=10;return -1;}return 0;
}
static inline int ggcGate71(const struct GgIo68 *io,struct GgcResult71 *r,unsigned w,uint32_t o){
 uint32_t v=0;if(ggcRead71(io,r,w,o,&v))return -1;
 return (v&1)?0:ggcWrite71(io,r,w,o,v|1);
}
static inline void ggcRun71(const struct GgIo68 *io,const struct GgResult68 *prereq,struct GgcResult71 *r){
 __builtin_memset(r,0,sizeof(*r));
 if(prereq->error || !prereq->cxReady || !prereq->smmuReady || prereq->complete!=3){r->error=1;return;}
 if(prereq->streams || (prereq->gx&0x80000000u)){r->error=14;return;}
#define CR71(w,o,p) do{if(ggcRead71(io,r,w,o,p))return;}while(0)
#define CW71(w,o,v) do{if(ggcWrite71(io,r,w,o,v))return;}while(0)
 r->step=1;
 CR71(GGC70_VOTE,0,&r->voteBefore);CR71(GG68_CC,0x1000,&r->pllBefore);r->pllMode=r->pllBefore;
 CR71(GG68_CC,0x1004,&r->pllOp);CR71(GG68_CC,0x1010,&r->pllL);CR71(GG68_CC,0x1014,&r->pllAlpha);CR71(GG68_CC,0x1018,&r->pllUser);
 CR71(GG68_CC,0x93f0,&r->hubBefore);CR71(GG68_CC,0x931c,&r->gmuBefore);CR71(GG68_CC,0x913c,&r->gmuClockBefore);
 // CLK_OFF can clear automatically after CX power-on. A running clock does not prove running firmware.
 // If register access is clocked, prove CM3 held in reset, HFI stopped, RSC idle and no TCM retention.
 // A running/busy/unknown controller is still refused, before any clock-source write.
 if(!(r->gmuClockBefore&0x80000000u)){
  CR71(GGC70_GMU,0x1f800*4-0x6a000,&r->resetBefore);
  CR71(GGC70_GMU,0x1f980*4-0x6a000,&r->hfiBefore);
  CR71(GGC70_RSCC,0x101*4,&r->busyBefore);
  CR71(GGC70_MISC,0x39*4,&r->retentionBefore);r->stateObserved=1;
  if(r->resetBefore!=1 || r->hfiBefore || r->busyBefore || r->retentionBefore){r->error=13;return;}
 }
 // Refuse unknown FSM ownership or a live PLL at a different rate. Do not retune live PLLs.
 unsigned running=(r->pllMode&1) && (r->pllOp&1);
 if((r->pllUser&(1u<<25)) || ((r->pllMode&1) != (r->pllOp&1)) ||
  (running && ((r->pllL&0xffff)!=0x16 || (r->pllAlpha&0xffff)!=0xeaaa || !(r->pllMode&0x80000000u) || !(r->pllUser&1)))){r->error=4;return;}
 r->step=2;
 r->voteAfter=r->voteBefore;
 if((r->voteBefore&0x18000)!=0x18000){CW71(GGC70_VOTE,0,r->voteBefore|0x18000);io->delay(io->cookie,10);}
 CR71(GGC70_VOTE,0,&r->voteAfter);if((r->voteAfter&0x18000)!=0x18000){r->error=6;return;}
 r->step=3;
 if(!running){
  static const uint32_t offsets[]={0x1010,0x1014,0x1020,0x1024,0x1028,0x101c,0x1030,0x1034,0x1038};
  static const uint32_t values[]={0x44440016,0xeaaa,0x20485699,0x00182261,0x82aa299c,5,3,0x9000,0x34};
  for(unsigned i=0;i<sizeof(offsets)/sizeof(offsets[0]);++i)CW71(GG68_CC,offsets[i],values[i]);
  CW71(GG68_CC,0x1000,r->pllMode&~1u);CW71(GG68_CC,0x1004,0);
  CR71(GG68_CC,0x1000,&r->pllMode);CW71(GG68_CC,0x1000,r->pllMode|4);CW71(GG68_CC,0x1004,1);
  if(ggcPoll71(io,r,GG68_CC,0x1000,0x80000000u,0x80000000u,1500,&r->pllMode,&r->lockPolls,5))return;
  CR71(GG68_CC,0x1018,&r->pllUser);CW71(GG68_CC,0x1018,r->pllUser|7);
  CR71(GG68_CC,0x1000,&r->pllMode);CW71(GG68_CC,0x1000,r->pllMode|1);
 }
 CR71(GG68_CC,0x1000,&r->pllMode);CR71(GG68_CC,0x1004,&r->pllOp);CR71(GG68_CC,0x1010,&r->pllL);CR71(GG68_CC,0x1014,&r->pllAlpha);
 CR71(GG68_CC,0x1020,&r->pllConfig);if(r->pllConfig!=0x20485699u){r->error=15;return;}
 if((r->pllMode&0x80000005u)!=0x80000005u || r->pllOp!=1 || (r->pllL&0xffff)!=0x16 || (r->pllAlpha&0xffff)!=0xeaaa){r->error=4;return;}
 r->step=4;if(ggcRcg71(io,r,0x93ec,0x505,&r->hubCfg,&r->hubPolls))return;
 r->step=5;if(ggcRcg71(io,r,0x9318,0x303,&r->gmuCfg,&r->gmuPolls))return;
 r->step=6;
 if(ggcGate71(io,r,GG68_CC,0x9004) || ggcGate71(io,r,GG68_CC,0x900c) || ggcGate71(io,r,GG68_CC,0x911c))return;
 io->delay(io->cookie,10);
 if(ggcGate71(io,r,GG68_CC,0x913c) || ggcGate71(io,r,GG68_CC,0x9144) || ggcGate71(io,r,GG68_GCC,0x154) ||
  ggcGate71(io,r,GG68_GCC,0x10) || ggcGate71(io,r,GG68_CC,0x9148))return;
 r->step=7;
 if(ggcPoll71(io,r,GG68_CC,0x913c,0x80000000u,0,200,&r->gmu,0,11))return;
 CR71(GG68_CC,0x911c,&r->ahb);CR71(GG68_CC,0x9144,&r->cxo);CR71(GG68_CC,0x9148,&r->hub);
 CR71(GG68_CC,0x900c,&r->demet);CR71(GG68_GCC,0x154,&r->axi);CR71(GG68_GCC,0x10,&r->memnoc);
 if((r->ahb&0x80000000u) || (r->cxo&0x80000000u) || (r->hub&0x80000000u) || (r->demet&0x80000000u) ||
  ((r->axi&0x80000000u) && !(r->axi&2)) || ((r->memnoc&0x80000000u) && !(r->memnoc&2))){r->error=12;return;}
 r->ready=1;r->step=8;
#undef CR71
#undef CW71
}
