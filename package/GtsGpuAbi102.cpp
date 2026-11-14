// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <IOKit/IOLib.h>
#include <console/serial_protos.h>
#include "ShengGmu.h"
#include <mach/mach_time.h>
#include "GtsGpuAbi102.h"
#include "GtsGpuCp94.h"
extern "C" void gts_gpu_wire_start103(ShengGmuDevice *,NativeAdrenoVm *,NativeAdrenoSubmit *,NativeAdrenoRing *,const GtsCpIo94 *);
extern "C" void gts_gpu_cp_quarantine94(ShengGmuDevice *);
static NativeAdrenoUserClient gtsAbiClient102;
static GtsAbiResult102 gtsAbiResult102;
static bool gtsAbiAttempted102;
extern "C" void gts_gpu_abi_start102(ShengGmuDevice *d,NativeAdrenoVm *vm,NativeAdrenoSubmit *submit,NativeAdrenoRing *ring,int (*healthy)(void *),void *cookie,const GtsCpIo94 *io){
 if(gtsAbiAttempted102)return;gtsAbiAttempted102=true;
 kprintf("GTSABI102 begin core=NativeAdrenoUserClient ABI=2 kernel-test=1 userspace=0 allocate-map-cpuview-free=1 bytes=4096 iova=100000000 GPU-work=0\n");
 unsigned status=gtsAbiRun102(&gtsAbiClient102,vm,submit,ring,healthy,cookie,&gtsAbiResult102);auto &r=gtsAbiResult102;
 kprintf("GTSABI102 status=%u phase=%u native=%x method=%u handle=%llu token=%u iova=%llx cpu-words=%u objects=%lu client-live=%lu submissions=%u retained-on-error=1 rendering=0\n",status,r.phase,r.status,r.method,r.handle,r.token,r.iova,r.words,vm?vm->objectCount():0,gtsAbiClient102.liveObjects(),ring?ring->submissions():0);
 if(status && d)gts_gpu_cp_quarantine94(d);
 else if(!status)gts_gpu_wire_start103(d,vm,submit,ring,io);
}
