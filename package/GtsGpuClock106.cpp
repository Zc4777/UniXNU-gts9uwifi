// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <IOKit/IOLib.h>
#include <console/serial_protos.h>
#include "ShengGmu.h"
#include "GtsGpuCp94.h"
#include "GtsGpuClock106.h"
struct GtsClockOwner106 {ShengGmuDevice *device;void *cookie;int (*healthy)(void *);};
static GtsClockOwner106 gtsClockOwner106;
static NativeAdrenoTimer gtsClockCp106,gtsClockGmu106;
static GtsClockResult106 gtsClockResult106;
static bool gtsClockAttempted106;
static int clockHealth106(void *p){auto o=static_cast<GtsClockOwner106 *>(p);return !o || !o->device || !o->healthy || o->healthy(o->cookie)?-1:0;}
static int clockCp106(void *p,uint32_t at,uint32_t *value){auto o=static_cast<GtsClockOwner106 *>(p);if(!value || (at!=0x980 && at!=0x981) || clockHealth106(p))return -1;return o->device->io.read32(o->device->io.cookie,ShengGmuGpu,size_t(at)*4,value);}
static int clockGmu106(void *p,uint32_t at,uint32_t *value){auto o=static_cast<GtsClockOwner106 *>(p);if(!value || (at!=0x14220 && at!=0x14224) || clockHealth106(p))return -1;return o->device->io.read32(o->device->io.cookie,ShengGmuCore,at,value);}
extern "C" const NativeAdrenoTimer *gts_gpu_clock_prepare106(ShengGmuDevice *d,const GtsCpIo94 *io){
 if(gtsClockAttempted106)return nullptr;gtsClockAttempted106=true;
 if(!d || !io || !io->healthy || !io->now || !io->idle)return nullptr;
 gtsClockOwner106={d,io->cookie,io->healthy};
 const GtsClockIo106 clock={{&gtsClockOwner106,clockCp106},{&gtsClockOwner106,clockGmu106},io->cookie,io->now,io->idle,io->healthy};
 unsigned status=gtsClockPrepare106(&clock,&gtsClockCp106,&gtsClockGmu106,&gtsClockResult106);const auto &r=gtsClockResult106;
 kprintf("GTSGPUCLOCK106 status=%u phase=%u native=%x samples=%u CP=%llx/%llx GMU=%llx/%llx cpu-us=%llu source=CP MMIO-writes=0 graphics=0\n",status,r.phase,r.native,r.samples,r.first_cp,r.last_cp,r.first_gmu,r.last_gmu,r.cpu_us);
 return status?nullptr:&gtsClockCp106;
}
