// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
#include "NativeAdrenoUserClient.h"
#include "NativeAdrenoSha256.h"
#include "GtsGpuCp94.h"
struct GtsRenderBo107 {uint64_t iova,bytes;uint32_t encoded_offset,encoded_bytes;uint8_t digest[32];};
struct GtsRenderCase107 {uint32_t count,target,output_words,ib_index;uint64_t ib_iova,ib_bytes,target_offset;const GtsRenderBo107 *bos;};
#include "GtsGpuRenderAssets107.h"
struct GtsRenderResult107 {unsigned phase,status,method,completed,fence,seen,polls,checked,triangle,other,code,attempted,failure_mask,visibility_mask,probe_mask;uint32_t errors[3],first_index[3],expected[3],observed[3],sample[3][4],shadow[3][4];};
struct GtsRenderStorage107 {NativeAdrenoRingClock clock;NativeAdrenoAbiSubmit submit;uint64_t handles[10];uint32_t tokens[10];NativeAdrenoMemory *memory[10];volatile uint32_t *cpu[10];};
static inline int gtsRenderHex107(char c){return c>='0' && c<='9'?c-'0':c>='a' && c<='f'?c-'a'+10:-1;}
static inline unsigned gtsRenderDecode107(unsigned round,unsigned index,uint8_t *out,size_t size){
 if(round>=3 || !out || index>=gtsRenderCases107[round].count)return 1;
 const auto &b=gtsRenderCases107[round].bos[index];
 if(size!=b.bytes || b.encoded_bytes>size || b.encoded_offset>sizeof(gtsRenderEncoded107)-1 || uint64_t(b.encoded_bytes)*2>sizeof(gtsRenderEncoded107)-1-b.encoded_offset)return 1;
 for(size_t i=0;i<size;++i)out[i]=0;
 for(uint32_t i=0;i<b.encoded_bytes;++i){int hi=gtsRenderHex107(gtsRenderEncoded107[b.encoded_offset+2*i]),lo=gtsRenderHex107(gtsRenderEncoded107[b.encoded_offset+2*i+1]);if(hi<0 || lo<0)return 2;out[i]=uint8_t((hi<<4)|lo);}
 uint8_t digest[32];NativeAdrenoSha256::hash(out,size,digest);for(unsigned i=0;i<32;++i)if(digest[i]!=b.digest[i])return 3;
 return 0;
}
static inline unsigned gtsRenderRunCore112(NativeAdrenoUserClient *c,NativeAdrenoVm *vm,NativeAdrenoSubmit *driver,NativeAdrenoRing *ring,const GtsCpIo94 *io,GtsRenderStorage107 *s,GtsRenderResult107 *r,unsigned baseline,uint64_t scope){
 if(!r)return 1;*r={};if((baseline!=14 && baseline!=17 && baseline!=20) || scope!=(uint64_t((baseline-14)/3+3)<<32))return 1;
 if(!c || !vm || !driver || !ring || !io || !s || !io->healthy || !io->now || !io->idle || io->healthy(io->cookie) || vm->objectCount()!=11 || driver->outstanding() || ring->outstanding() || ring->lastSubmitted()!=baseline || ring->completedFence()!=baseline)return 1;
 s->clock={io->cookie,io->now,io->idle};const auto &clock=s->clock;const auto &finalCase=gtsRenderCases107[2];
 r->phase=1;r->status=c->open(2,vm,driver,ring,48,36);if(r->status)return 2;
 r->status=c->setScope(scope,UINT64_C(0x100000000),0x100000);if(r->status)return 2;
 for(unsigned i=0;i<10;++i){
  const auto &b=finalCase.bos[i];if(!b.bytes || (b.iova|b.bytes)&4095 || b.iova<UINT64_C(0x100000000) || b.iova+b.bytes>UINT64_C(0x100100000))return 3;
  NativeAdrenoAbiBoAlloc alloc={b.bytes,12,1};NativeAdrenoAbiBoAllocReply reply={};r->method=2;r->status=c->dispatch(2,&alloc,sizeof(alloc),&reply,sizeof(reply),&clock);s->handles[i]=reply.handle;if(r->status || !reply.handle || io->healthy(io->cookie))return 3;
  NativeAdrenoAbiBoMap map={reply.handle,b.iova,3,0,2,0};NativeAdrenoAbiBoMapReply mapped={};r->method=3;r->status=c->dispatch(3,&map,sizeof(map),&mapped,sizeof(mapped),&clock);if(r->status || mapped.iova!=map.iova)return 3;
  NativeAdrenoAbiBoCpuMap lease={reply.handle};NativeAdrenoAbiBoCpuMapReply view={};r->method=13;r->status=c->dispatch(13,&lease,sizeof(lease),&view,sizeof(view),&clock);s->tokens[i]=view.token;if(r->status || !view.token || view.bytes!=b.bytes || view.reserved)return 3;
  auto memory=c->memoryForToken(view.token);s->memory[i]=memory;if(!memory || !memory->mapping() || !memory->writeCombined() || memory->quarantined() || memory->deviceReferences()!=1 || !NativeAdrenoPagesUncached(memory->spans(),memory->spanCount()))return 3;
  s->cpu[i]=static_cast<volatile uint32_t *>(memory->mapping());
 }
 if(vm->objectCount()!=21)return 3;
 for(unsigned round=0;round<3;++round){
  const auto &task=gtsRenderCases107[round];r->phase=2;if(io->healthy(io->cookie) || task.count>10 || task.target>=task.count || task.ib_index>=task.count)return 4;
  for(unsigned i=0;i<10;++i){
   const auto &b=finalCase.bos[i];auto bytes=reinterpret_cast<volatile uint8_t *>(s->cpu[i]);
   if(driver->outstanding() || ring->outstanding() || s->memory[i]->deviceReferences()!=1)return 4;
   if(i<task.count){if(task.bos[i].iova!=b.iova || task.bos[i].bytes!=b.bytes || gtsRenderDecode107(round,i,reinterpret_cast<uint8_t *>(const_cast<uint32_t *>(s->cpu[i])),b.bytes))return 4;}
   else for(uint64_t j=0;j<b.bytes;++j)bytes[j]=0;
   if(s->memory[i]->publishForDevice(0,b.bytes,false))return 4;
  }
  const auto &target=finalCase.bos[task.target];if(task.target_offset&3 || task.target_offset+uint64_t(task.output_words)*4>target.bytes)return 4;
  auto pixels=s->cpu[task.target]+task.target_offset/4;for(unsigned i=0;i<task.output_words;++i)if(pixels[i]!=(round==2?0x5a5a5a5au:0xdeadbeefu))return 4;
  for(unsigned i=0;i<10;++i)if(s->memory[i]->holdForDevice())return 4;
  s->submit={};s->submit.buffer_count=1;s->submit.buffers[0]={s->handles[task.ib_index],task.ib_iova,task.ib_bytes};
  NativeAdrenoAbiSubmitReply submitted={};r->phase=3;r->method=5;r->status=c->dispatch(5,&s->submit,sizeof(s->submit),&submitted,sizeof(submitted),&clock);r->fence=uint32_t(submitted.fence);if(r->status || submitted.fence!=baseline+1+round || !driver->outstanding())return 5;
  GtsCpResult94 wait={};unsigned waited=gtsCpWait94(io,ring,r->fence,&r->seen,&wait);r->polls+=wait.polls;if(waited){r->status=waited;return 6;}
  NativeAdrenoAbiWaitFence fence={submitted.fence,0};r->method=6;r->status=c->dispatch(6,&fence,sizeof(fence),nullptr,0,&clock);if(r->status || driver->outstanding() || ring->outstanding())return 7;
  for(unsigned i=0;i<10;++i)if(s->memory[i]->retireAfterQuiescence() || s->memory[i]->deviceReferences()!=1 || s->memory[i]->acquireDeviceWrites(0,finalCase.bos[i].bytes))return 7;
  r->phase=4;if(io->healthy(io->cookie))return 7;unsigned tri=0,other=0;const auto probe=s->cpu[9]+(finalCase.bos[9].bytes-4096)/4;
  ++r->attempted;for(unsigned i=0;i<4;++i){r->sample[round][i]=pixels[i];r->shadow[round][i]=probe[i];}
  for(unsigned i=0;i<1024;++i){
   if(i<16){if(probe[i]!=pixels[i])r->visibility_mask|=1u<<round;}
   else if(probe[i]!=0x10900000u+i)r->probe_mask|=1u<<round;
  }
  for(unsigned i=0;i<task.output_words;++i){uint32_t value=pixels[i],expected=0;bool bad=false;
   if(round==0){expected=i<512?0xc0ffee42u:0xdeadbeefu;bad=value!=expected;}
   else if(round==1){expected=i*3+0x1000;bad=value!=expected;}
   else if(value==0xff0080ffu || value==0xff007fffu)++tri;else if(value!=0xffff0000u){++other;expected=0xffff0000u;bad=true;}
   if(bad){if(!r->errors[round]){r->first_index[round]=i;r->expected[round]=expected;r->observed[round]=value;}++r->errors[round];}
   ++r->checked;
  }
  if(round==2){r->triangle=tri;r->other=other;if(tri<480 || tri>544){if(!r->errors[round])r->first_index[round]=~0u;++r->errors[round];}}
  if(r->errors[round] || ((r->visibility_mask|r->probe_mask)&(1u<<round)))r->failure_mask|=1u<<round;
  else ++r->completed;
  // Independent known-idle tasks may continue after a pixel mismatch; never after a fence, health or lifetime failure.
 }
 if(r->failure_mask)return 8;
 r->phase=5;
 for(unsigned i=0;i<10;++i){
  if(io->healthy(io->cookie) || driver->outstanding() || ring->outstanding())return 9;
  NativeAdrenoAbiBoCpuUnmap unlease={s->handles[i],s->tokens[i],0};r->method=14;r->status=c->dispatch(14,&unlease,sizeof(unlease),nullptr,0,&clock);if(r->status)return 9;
  NativeAdrenoAbiBoFree free={s->handles[i]};r->method=4;r->status=c->dispatch(4,&free,sizeof(free),nullptr,0,&clock);if(r->status)return 9;
 }
 r->status=c->close();if(r->status || c->liveObjects() || vm->objectCount()!=11 || driver->outstanding() || ring->lastSubmitted()!=baseline+3 || ring->completedFence()!=baseline+3 || io->healthy(io->cookie))return 10;
 r->phase=6;return 0;
}

static inline unsigned gtsRenderRunAt112(NativeAdrenoUserClient *c,NativeAdrenoVm *vm,NativeAdrenoSubmit *driver,NativeAdrenoRing *ring,const GtsCpIo94 *io,GtsRenderStorage107 *s,GtsRenderResult107 *r,unsigned baseline,uint64_t scope){unsigned code=gtsRenderRunCore112(c,vm,driver,ring,io,s,r,baseline,scope);if(r)r->code=code;return code;}
static inline unsigned gtsRenderRun107(NativeAdrenoUserClient *c,NativeAdrenoVm *vm,NativeAdrenoSubmit *driver,NativeAdrenoRing *ring,const GtsCpIo94 *io,GtsRenderStorage107 *s,GtsRenderResult107 *r){return gtsRenderRunAt112(c,vm,driver,ring,io,s,r,14,UINT64_C(3)<<32);}
