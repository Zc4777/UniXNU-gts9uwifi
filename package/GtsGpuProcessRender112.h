// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
#include "NativeAdrenoGpuContext.h"
#include "NativeAdrenoSubmit.h"
struct GtsProcessRenderResult112 {
 uint32_t phase,code,cycle,work_code,create_status,forget_status,destroy_status,read_status,live_before,live_after,asid,reserved;
 uint64_t kernel_ttbr,child_ttbr,seen_ttbr,restored_ttbr;
};
using GtsProcessRenderWork112=unsigned (*)(void *,NativeAdrenoVm *,NativeAdrenoSubmit *,NativeAdrenoRing *);
// Caller owns the original publisher lock. A failed child is retained, never destroyed while its DMA/BO lifetime is uncertain.
static inline unsigned gtsProcessRenderRun112(unsigned cycle,GtsProcessRenderWork112 work,void *cookie,NativeAdrenoGpuContext *context,NativeAdrenoVm *kernel,NativeAdrenoSubmit *submit,NativeAdrenoRing *ring,const NativeAdrenoRingClock *clock,NativeAdrenoProcessVm **retained,GtsProcessRenderResult112 *r){
 if(!r)return 1;*r={};r->phase=1;r->cycle=cycle;
 auto fail=[&](unsigned code){r->code=code;r->live_after=context?context->liveVms():0;return code;};
 if(cycle>=2 || !work || !context || !kernel || !submit || !ring || !clock || !retained || *retained)return fail(1);
 unsigned base=17+cycle*3;r->live_before=context->liveVms();
 if(r->live_before || context->vm()!=kernel || kernel->objectCount()!=11 || submit->tableMode()!=1 || submit->outstanding() || ring->outstanding() || ring->lastSubmitted()!=base || ring->completedFence()!=base)return fail(2);
 r->phase=2;r->read_status=context->readTtbr0(&r->kernel_ttbr);if(r->read_status || r->kernel_ttbr!=kernel->ttbr0())return fail(3);
 r->phase=3;NativeAdrenoProcessVm *child=nullptr;r->create_status=context->createVm(&child);if(r->create_status || !child)return fail(4);*retained=child;
 auto vm=child->vm();if(!vm || context->liveVms()!=1 || vm->objectCount()!=11)return fail(4);r->child_ttbr=vm->ttbr0();r->asid=vm->asid();
 if(r->child_ttbr==r->kernel_ttbr || r->asid<16)return fail(4);
 r->phase=4;r->work_code=work(cookie,vm,submit,ring);if(r->work_code)return fail(5);
 if(vm->objectCount()!=11 || submit->outstanding() || ring->outstanding() || ring->lastSubmitted()!=base+3 || ring->completedFence()!=base+3)return fail(5);
 r->phase=5;r->read_status=context->readTtbr0(&r->seen_ttbr);if(r->read_status || r->seen_ttbr!=r->child_ttbr)return fail(6);
 r->phase=6;r->forget_status=submit->forgetVm(vm,clock,2000000);if(r->forget_status)return fail(7);
 r->phase=7;r->read_status=context->readTtbr0(&r->restored_ttbr);if(r->read_status || r->restored_ttbr!=r->kernel_ttbr)return fail(8);
 r->phase=8;r->destroy_status=context->destroyVm(child);if(r->destroy_status)return fail(9);*retained=nullptr;r->live_after=context->liveVms();
 if(r->live_after || kernel->objectCount()!=11 || submit->outstanding() || ring->outstanding())return fail(10);
 r->phase=10;r->code=0;return 0;
}
