// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
extern "C" void gts_gop_presenter_static_init142(void);
extern "C" IOService *native_gop_presenter_create(void);
extern "C" void native_gop_presenter_set_source(IOService *,IOService *);
extern "C" bool native_gop_gpu_offer(IOService *,void *,IOMemoryDescriptor *,uint64_t,uint32_t,uint32_t,uint32_t);
static IOService *gtsPresenter142;
static void gtsStartPresenter142(IOService *parent,IOService *nub) {
 if(gtsPresenter142 || !parent || !nub)return;
 IOService *service=native_gop_presenter_create();bool initialized=false,attached=false,started=false;
 if(service && (initialized=service->init())) {
  native_gop_presenter_set_source(service,nub);
  attached=service->attach(parent);if(attached)started=service->start(parent);
 }
 kprintf("GTSPRESENT144 init=%u attached=%u started=%u normal-desktop=1 full-scanout=1 swap-wait=1\n",initialized,attached,started);
 if(started){gtsPresenter142=service;return;}
 if(attached)service->detach(parent);if(service)service->release();
}
