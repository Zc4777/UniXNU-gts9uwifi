// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <IOKit/IOLib.h>
#include <console/serial_protos.h>
#include "ShengGmu.h"
#include "GtsGmuGx84Source.h"
#include "GtsGpuInit88.h"
#include "GtsGpuStage85.h"
extern "C" void gts_gpu_ring_prepare93(ShengGmuDevice *,int (*)(void *),const GtsGpuView85 *,size_t);
#include "GtsGpuInit88Source.h"
extern "C" unsigned gts_gpu_init_run88(const GtsGpuInitIo88 *io,const GtsGpuInitOp88 *ops,size_t count,GtsGpuInitResult88 *r){return gtsGpuInit88(io,ops,count,r);}
struct GtsGpuOwner88 {ShengGmuDevice *device;int (*healthy)(void *);};
static GtsGpuOwner88 gtsGpuOwner88;
static GtsGpuInitResult88 gtsGpuInitResult88;
static bool gtsGpuInitAttempt88;
static int health88(void *p){auto o=static_cast<GtsGpuOwner88 *>(p);return !o || !o->device || !o->healthy || o->healthy(nullptr)?-1:0;}
static int read88(void *p,unsigned w,uint32_t at,uint32_t *v){auto o=static_cast<GtsGpuOwner88 *>(p);if(!v || health88(p))return -1;return o->device->io.read32(o->device->io.cookie,w?ShengGmuGpu:ShengGmuCore,at,v);}
static int write88(void *p,unsigned w,uint32_t at,uint32_t v){
 auto o=static_cast<GtsGpuOwner88 *>(p);if(health88(p))return -1;
 // Exact immutable plan membership. Only the zero GPU IRQ mask may target interrupt delivery.
 bool allowed=false;for(const auto &op:gtsGpuInitPlan88)if(op.window==w && op.offset==at && op.value==v){allowed=true;break;}
 if(!allowed)return -1;return o->device->io.write32(o->device->io.cookie,w?ShengGmuGpu:ShengGmuCore,at,v);
}
extern "C" void gts_gpu_init88(ShengGmuDevice *d,int (*healthy)(void *),const GtsGpuView85 *views,size_t count){
 if(gtsGpuInitAttempt88)return;gtsGpuInitAttempt88=true;gtsGpuOwner88={d,healthy};
 if(health88(&gtsGpuOwner88)){kprintf("GTSINIT92 refused=unhealthy\n");return;}
 const GtsGpuInitIo88 io={&gtsGpuOwner88,read88,write88,health88};
 kprintf("GTSINIT92 begin ops=%lu source=pinned-A740 HWCG=off-bringup busy-mask=measured-2f7fff GMEM-last-page=12ff000 clock-table-commit-before-readback=1 IRQ=masked SQE-start=0 CP-start=0\n",sizeof(gtsGpuInitPlan88)/sizeof(gtsGpuInitPlan88[0]));
 unsigned status=gts_gpu_init_run88(&io,gtsGpuInitPlan88,sizeof(gtsGpuInitPlan88)/sizeof(gtsGpuInitPlan88[0]),&gtsGpuInitResult88);auto &r=gtsGpuInitResult88;
 kprintf("GTSINIT92 status=%u phase=%u writes=%u verified=%u index=%u offset=%x expected=%x observed=%x acceleration=0\n",status,r.phase,r.writes,r.verified,r.index,r.offset,r.expected,r.observed);
 if(!status)gts_gpu_ring_prepare93(d,healthy,views,count);
 if(status){d->poisoned=1;d->hfi.poisoned=1;uint32_t reset=~0u;int s=d->io.write32(d->io.cookie,ShengGmuCore,GTSGX84_RESET,1);if(!s)s=d->io.read32(d->io.cookie,ShengGmuCore,GTSGX84_RESET,&reset);kprintf("GTSINIT92 retained=1 reset-verified=%u replay=0\n",!s && reset==1);}
}
