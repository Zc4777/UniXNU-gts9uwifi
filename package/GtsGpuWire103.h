// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
#include "NativeAdrenoUserClient.h"
#include "GtsGpuCp94.h"
struct GtsWireResult103 {unsigned phase,status,method,rounds,fence,seen,words,polls;uint64_t handles[2];uint32_t tokens[2];};
struct GtsWireScratch103 {NativeAdrenoAbiSubmit submit;NativeAdrenoRingClock clock;};
static inline unsigned gtsWireRun103(NativeAdrenoUserClient *c,NativeAdrenoVm *vm,NativeAdrenoSubmit *driver,NativeAdrenoRing *ring,const GtsCpIo94 *io,GtsWireScratch103 *storage,GtsWireResult103 *r){
 if(!r)return 1;*r={};
 if(!c || !vm || !driver || !ring || !io || !storage || !io->healthy || !io->now || !io->idle || io->healthy(io->cookie) || vm->poisoned() || driver->poisoned() || ring->poisoned() || vm->objectCount()!=11 || driver->outstanding() || ring->outstanding() || ring->lastSubmitted()!=10 || ring->completedFence()!=10)return 1;
 storage->clock={io->cookie,io->now,io->idle};const auto &clock=storage->clock;
 r->phase=1;r->status=c->open(2,vm,driver,ring,48,36);if(r->status)return 2;
 r->status=c->setScope(UINT64_C(2)<<32,UINT64_C(0x100000000),65536);if(r->status)return 2;
 NativeAdrenoMemory *memory[2]={};volatile uint32_t *cpu[2]={};
 for(unsigned i=0;i<2;++i){
  NativeAdrenoAbiBoAlloc alloc={4096,12,1};NativeAdrenoAbiBoAllocReply reply={};r->method=2;r->status=c->dispatch(2,&alloc,sizeof(alloc),&reply,sizeof(reply),nullptr);r->handles[i]=reply.handle;if(r->status || !reply.handle || io->healthy(io->cookie))return 3;
  NativeAdrenoAbiBoMap map={reply.handle,UINT64_C(0x100000000)+4096*i,3,0,2,0};NativeAdrenoAbiBoMapReply mapped={};r->method=3;r->status=c->dispatch(3,&map,sizeof(map),&mapped,sizeof(mapped),nullptr);if(r->status || mapped.iova!=map.iova)return 3;
  NativeAdrenoAbiBoCpuMap lease={reply.handle};NativeAdrenoAbiBoCpuMapReply view={};r->method=13;r->status=c->dispatch(13,&lease,sizeof(lease),&view,sizeof(view),nullptr);r->tokens[i]=view.token;if(r->status || !view.token || view.bytes!=4096 || view.reserved)return 3;
  memory[i]=c->memoryForToken(view.token);if(!memory[i] || !memory[i]->writeCombined() || !memory[i]->mapping() || memory[i]->quarantined() || memory[i]->deviceReferences()!=1 || !NativeAdrenoPagesUncached(memory[i]->spans(),memory[i]->spanCount()))return 3;
  cpu[i]=static_cast<volatile uint32_t *>(memory[i]->mapping());
 }
 if(vm->objectCount()!=13 || cpu[0]==cpu[1] || r->handles[0]==r->handles[1])return 3;
 for(unsigned round=0;round<2;++round){
  r->phase=2;if(io->healthy(io->cookie))return 4;uint32_t marker=0x103a7401u+round,guard=0xb16b0103u;
  uint32_t ib[5]={};if(AdrenoPM4Type7(0x3d,3,&ib[0]) || AdrenoPM4Type7(0x12,0,&ib[4]))return 4;
  ib[1]=0x1000;ib[2]=1;ib[3]=marker;
  for(unsigned i=0;i<1024;++i){cpu[0][i]=i<5?ib[i]:guard;cpu[1][i]=guard;}cpu[1][0]=~marker;
  if(memory[0]->publishForDevice(0,4096,false) || memory[1]->publishForDevice(0,4096,false) || memory[1]->holdForDevice())return 4;
  storage->submit={};storage->submit.buffer_count=1;storage->submit.buffers[0]={r->handles[0],UINT64_C(0x100000000),20};
  NativeAdrenoAbiSubmitReply submitted={};r->method=5;r->status=c->dispatch(5,&storage->submit,sizeof(storage->submit),&submitted,sizeof(submitted),&clock);r->fence=uint32_t(submitted.fence);
  if(r->status || submitted.fence!=11+round || !driver->outstanding() || memory[0]->deviceReferences()!=2 || memory[1]->deviceReferences()!=2)return 5;
  GtsCpResult94 wait={};unsigned waited=gtsCpWait94(io,ring,r->fence,&r->seen,&wait);r->polls+=wait.polls;if(waited){r->status=waited;return 6;}
  NativeAdrenoAbiWaitFence fence={submitted.fence,0};r->method=6;r->status=c->dispatch(6,&fence,sizeof(fence),nullptr,0,&clock);if(r->status || driver->outstanding() || memory[0]->deviceReferences()!=1)return 7;
  if(memory[1]->retireAfterQuiescence() || memory[1]->deviceReferences()!=1 || memory[1]->acquireDeviceWrites(0,4096) || memory[0]->acquireDeviceWrites(0,4096) || io->healthy(io->cookie))return 7;
  r->phase=3;for(unsigned i=0;i<1024;++i){if(cpu[0][i]!=(i<5?ib[i]:guard) || cpu[1][i]!=(i?guard:marker))return 8;++r->words;}++r->rounds;
 }
 r->phase=4;
 for(unsigned i=0;i<2;++i){
  if(io->healthy(io->cookie) || driver->outstanding() || ring->outstanding())return 9;
  NativeAdrenoAbiBoCpuUnmap unlease={r->handles[i],r->tokens[i],0};r->method=14;r->status=c->dispatch(14,&unlease,sizeof(unlease),nullptr,0,nullptr);if(r->status)return 9;
  NativeAdrenoAbiBoFree free={r->handles[i]};r->method=4;r->status=c->dispatch(4,&free,sizeof(free),nullptr,0,nullptr);if(r->status)return 9;
 }
 r->status=c->close();if(r->status || c->liveObjects() || vm->objectCount()!=11 || ring->lastSubmitted()!=12 || ring->completedFence()!=12 || driver->outstanding() || io->healthy(io->cookie))return 10;
 r->phase=5;return 0;
}
