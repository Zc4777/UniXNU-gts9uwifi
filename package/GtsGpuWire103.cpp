// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <IOKit/IOLib.h>
#include <console/serial_protos.h>
#include "ShengGmu.h"
#include "GtsGpuWire103.h"
extern "C" void gts_gpu_cp_quarantine94(ShengGmuDevice *);
extern "C" void gts_gpu_publish_start104(ShengGmuDevice *,NativeAdrenoVm *,NativeAdrenoSubmit *,NativeAdrenoRing *,const GtsCpIo94 *);
static NativeAdrenoUserClient gtsWireClient103;
static GtsWireScratch103 gtsWireScratch103;
static GtsWireResult103 gtsWireResult103;
static bool gtsWireAttempted103,gtsWireEnabled103;
extern "C" bool gts_gpu_wire_enabled103(void){return gtsWireEnabled103;}
extern "C" void gts_gpu_wire_start103(ShengGmuDevice *d,NativeAdrenoVm *vm,NativeAdrenoSubmit *driver,NativeAdrenoRing *ring,const GtsCpIo94 *io){
 if(gtsWireAttempted103)return;gtsWireAttempted103=true;gtsWireEnabled103=true;
 kprintf("GTSWIRE103 begin official-client-ABI=2 fresh-BOs=2 iova=100000000/100001000 context-reset=1 bounded=1 userspace=0 rendering=0\n");
 unsigned status=gtsWireRun103(&gtsWireClient103,vm,driver,ring,io,&gtsWireScratch103,&gtsWireResult103);auto &r=gtsWireResult103;
 kprintf("GTSWIRE103 status=%u phase=%u native=%x method=%u rounds=%u fence=%u/%u checked-words=%u polls=%u objects=%lu client-live=%lu driver-outstanding=%lu submissions=%u retained-on-error=1 rendering=0\n",status,r.phase,r.status,r.method,r.rounds,r.fence,r.seen,r.words,r.polls,vm?vm->objectCount():0,gtsWireClient103.liveObjects(),driver?driver->outstanding():0,ring?ring->submissions():0);
 gtsWireEnabled103=false;if(status && d)gts_gpu_cp_quarantine94(d);
 else if(!status)gts_gpu_publish_start104(d,vm,driver,ring,io);
}
