// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
#include "NativeAdrenoUserClient.h"
struct GtsAbiResult102 {uint32_t phase,status,method,words,token;uint64_t handle,iova;};
static inline unsigned gtsAbiRun102(NativeAdrenoUserClient *c,NativeAdrenoVm *vm,NativeAdrenoSubmit *submit,NativeAdrenoRing *ring,int (*healthy)(void *),void *cookie,GtsAbiResult102 *r){
 if(!r)return 1;*r={};
 if(!c || !vm || !submit || !ring || !healthy || healthy(cookie) || vm->poisoned() || submit->poisoned() || ring->poisoned() || vm->objectCount()!=11 || submit->outstanding() || ring->outstanding() || ring->lastSubmitted()!=10 || ring->completedFence()!=10)return 1;
 r->phase=1;r->status=c->open(NativeAdrenoAbiVersion,vm,submit,ring,48,36);if(r->status)return 2;
 r->status=c->setScope(UINT64_C(1)<<32,UINT64_C(0x100000000),65536);if(r->status)return 2;
 NativeAdrenoAbiParams params={};r->method=NativeAdrenoMethodQuery;r->status=c->dispatch(r->method,nullptr,0,&params,sizeof(params),nullptr);
 if(r->status || params.abi_version!=2 || params.input_bits!=48 || params.output_bits!=36 || (params.flags&NativeAdrenoParamsOwnedCoherent))return 3;
 r->phase=2;NativeAdrenoAbiBoAlloc alloc={4096,12,1};NativeAdrenoAbiBoAllocReply ar={};r->method=NativeAdrenoMethodBoAlloc;r->status=c->dispatch(r->method,&alloc,sizeof(alloc),&ar,sizeof(ar),nullptr);r->handle=ar.handle;if(r->status || !ar.handle)return 4;
 if(healthy(cookie))return 4;
 NativeAdrenoAbiBoMap map={ar.handle,UINT64_C(0x100000000),3,0,2,0};NativeAdrenoAbiBoMapReply mr={};r->method=NativeAdrenoMethodBoMap;r->status=c->dispatch(r->method,&map,sizeof(map),&mr,sizeof(mr),nullptr);r->iova=mr.iova;if(r->status || mr.iova!=map.iova || vm->objectCount()!=12)return 5;
 r->phase=3;NativeAdrenoAbiBoCpuMap cm={ar.handle};NativeAdrenoAbiBoCpuMapReply cr={};r->method=NativeAdrenoMethodBoCpuMap;r->status=c->dispatch(r->method,&cm,sizeof(cm),&cr,sizeof(cr),nullptr);r->token=cr.token;if(r->status || !cr.token || cr.bytes!=4096 || cr.reserved)return 6;
 auto memory=c->memoryForToken(cr.token);if(!memory || memory->bytes()!=4096 || !memory->writeCombined() || memory->quarantined() || !NativeAdrenoPagesUncached(memory->spans(),memory->spanCount()) || !memory->mapping() || memory->deviceReferences()!=1)return 6;
 auto words=static_cast<volatile uint32_t *>(memory->mapping());for(unsigned i=0;i<1024;++i)words[i]=0xa740b102u^(i*0x9e3779b9u);
 if(memory->publishForDevice(0,4096,false) || healthy(cookie))return 7;
 for(unsigned i=0;i<1024;++i){if(words[i]!=(0xa740b102u^(i*0x9e3779b9u)))return 7;++r->words;}
 r->phase=4;NativeAdrenoAbiBoCpuUnmap unmap={ar.handle,cr.token,0};r->method=NativeAdrenoMethodBoCpuUnmap;r->status=c->dispatch(r->method,&unmap,sizeof(unmap),nullptr,0,nullptr);if(r->status || c->mappingLeases(cr.token))return 8;
 if(healthy(cookie) || ring->outstanding() || submit->outstanding())return 8;
 NativeAdrenoAbiBoFree free={ar.handle};r->method=NativeAdrenoMethodBoFree;r->status=c->dispatch(r->method,&free,sizeof(free),nullptr,0,nullptr);if(r->status || c->liveObjects() || vm->objectCount()!=11)return 9;
 r->status=c->close();if(r->status || healthy(cookie) || ring->lastSubmitted()!=10 || ring->completedFence()!=10 || ring->outstanding() || submit->outstanding())return 10;
 r->phase=5;return 0;
}
