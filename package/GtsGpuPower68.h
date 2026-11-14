// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
#include <stdint.h>
// SM8550: Linux gpucc-sm8550.c, gcc-sm8550.c, sm8550.dtsi and gdsc.c.
// Stage 1 observes; 2 enables the configuration AHB gate; 3 votes CX + SMMU clock.
// No PLL, GX, reset, command processor, SMMU translation or firmware writes.
enum { GG68_GCC, GG68_CC, GG68_SMMU, GG68_WINDOWS };
struct GgIo68 { void *cookie; int (*read)(void *,unsigned,uint32_t,uint32_t *);
 int (*write)(void *,unsigned,uint32_t,uint32_t); void (*delay)(void *,unsigned); };
struct GgResult68 {
 unsigned stage,complete,writes,cxReady,smmuReady,step; int error;
 uint32_t ahbBefore,ahbAfter,cxBefore,cxAfter,cxHw,gx,ccAhb,ccSmmu,ccGmu;
 uint32_t memnocBefore,memnocAfter,dvmBefore,dvmAfter;
 uint32_t scr0,id0,id1,id2,gfsr,streams,firstSmr,firstS2cr;
};
static inline int ggRead68(const struct GgIo68 *io,struct GgResult68 *r,unsigned w,uint32_t o,uint32_t *v){
 if(io->read(io->cookie,w,o,v)){r->error=1;return -1;}return 0;
}
static inline int ggWrite68(const struct GgIo68 *io,struct GgResult68 *r,unsigned w,uint32_t o,uint32_t v){
 if(io->write(io->cookie,w,o,v)){r->error=2;return -1;}++r->writes;return 0;
}
static inline void ggRun68(const struct GgIo68 *io,unsigned stage,struct GgResult68 *r){
 __builtin_memset(r,0,sizeof(*r));r->stage=stage;
 if(stage<1 || stage>3){r->error=3;return;}
#define GR68(w,o,p) do{if(ggRead68(io,r,w,o,p))return;}while(0)
#define GW68(w,o,v) do{if(ggWrite68(io,r,w,o,v))return;}while(0)
 r->step=1;GR68(GG68_GCC,4,&r->ahbBefore);r->ahbAfter=r->ahbBefore;
 if(!(r->ahbAfter&1) && stage>=2){GW68(GG68_GCC,4,r->ahbBefore|1);GR68(GG68_GCC,4,&r->ahbAfter);}
 if(!(r->ahbAfter&1)){r->complete=1;r->error=7;return;}
 r->step=2;GR68(GG68_CC,0x9108,&r->cxBefore);r->cxAfter=r->cxBefore;
 GR68(GG68_CC,0x953c,&r->cxHw);GR68(GG68_CC,0x905c,&r->gx);
 GR68(GG68_CC,0x911c,&r->ccAhb);GR68(GG68_CC,0x7000,&r->ccSmmu);GR68(GG68_CC,0x913c,&r->ccGmu);
 // Votable CX: its HLOS collapse vote must be cleared even if another owner powers it.
 if(stage>=3 && ((r->cxBefore&1) || !(r->cxHw&0x80000000u))){
  GW68(GG68_CC,0x9108,r->cxBefore&~1u);io->delay(io->cookie,1);
  for(unsigned us=0;;us+=10){GR68(GG68_CC,0x953c,&r->cxHw);
   if(r->cxHw&0x80000000u)break;if(us>=2000){r->error=4;return;}io->delay(io->cookie,10);}
  // CX has no cxc registers in the SM8550 clock driver. Only RETAIN_FF applies.
  GR68(GG68_CC,0x9108,&r->cxAfter);io->delay(io->cookie,1);
  GW68(GG68_CC,0x9108,r->cxAfter|(1u<<11));GR68(GG68_CC,0x9108,&r->cxAfter);
 }
 r->cxReady=!(r->cxAfter&1) && !!(r->cxHw&0x80000000u);
 if(!r->cxReady){r->complete=2;r->error=8;return;}
 // All four clocks listed by SM8550's adreno_smmu node, in DT order.
 // HLOS is voted; MEMNOC has HWCG; DVM and AHB use BRANCH_HALT_DELAY (10 us).
 r->step=3;
 if(stage>=3){
  if(!(r->ccSmmu&1))GW68(GG68_CC,0x7000,r->ccSmmu|1);
  for(unsigned us=0;;us+=1){GR68(GG68_CC,0x7000,&r->ccSmmu);
   if(!(r->ccSmmu&0x80000000u))break;if(us>=200){r->error=5;return;}io->delay(io->cookie,1);}
 }
 if(!(r->ccSmmu&1) || (r->ccSmmu&0x80000000u)){r->complete=2;r->error=9;return;}
 r->step=4;GR68(GG68_GCC,0x10,&r->memnocBefore);r->memnocAfter=r->memnocBefore;
 if(stage>=3){
  if(!(r->memnocBefore&1))GW68(GG68_GCC,0x10,r->memnocBefore|1);
  for(unsigned us=0;;us+=1){GR68(GG68_GCC,0x10,&r->memnocAfter);
   // Linux skips the halt check when HWCG is enabled; idle CLK_OFF can stay set.
   if((r->memnocAfter&1) && ((r->memnocAfter&2) || !(r->memnocAfter&0x80000000u)))break;
   if(us>=200){r->error=10;return;}io->delay(io->cookie,1);}
 }
 if(!(r->memnocAfter&1) || (!(r->memnocAfter&2) && (r->memnocAfter&0x80000000u))){r->complete=2;r->error=10;return;}
 r->step=5;GR68(GG68_GCC,0x18,&r->dvmBefore);r->dvmAfter=r->dvmBefore;
 if(stage>=3){GW68(GG68_GCC,0x18,r->dvmBefore|1);io->delay(io->cookie,10);GR68(GG68_GCC,0x18,&r->dvmAfter);}
 if(r->dvmAfter&0x80000000u){r->complete=2;r->error=11;return;}
 r->step=6;
 if(stage>=3){GW68(GG68_CC,0x911c,r->ccAhb|1);io->delay(io->cookie,10);GR68(GG68_CC,0x911c,&r->ccAhb);}
 // AHB was 0 after enabling on this tablet: no CLK_OFF, although bit 0 did not stick.
 // BRANCH_HALT_DELAY does not require enable-bit readback. Retain an extra CLK_OFF guard.
 if(r->ccAhb&0x80000000u){r->complete=2;r->error=12;return;}
 r->step=7;
 GR68(GG68_SMMU,0,&r->scr0);GR68(GG68_SMMU,0x20,&r->id0);GR68(GG68_SMMU,0x24,&r->id1);
 GR68(GG68_SMMU,0x28,&r->id2);GR68(GG68_SMMU,0x48,&r->gfsr);
 if(!r->id0 || r->id0==0xffffffffu || !(r->id1&0xff) || (r->id0&0xff)>128){r->error=6;return;}
 unsigned n=r->id0&0xff;
 for(unsigned i=0;i<n;++i){uint32_t smr=0;GR68(GG68_SMMU,0x800+4*i,&smr);
  if(smr&0x80000000u){if(!r->streams){r->firstSmr=smr;GR68(GG68_SMMU,0xc00+4*i,&r->firstS2cr);}++r->streams;}}
 r->smmuReady=1;r->complete=3;r->step=8;
#undef GR68
#undef GW68
}
