// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <IOKit/IOLib.h>
#include <console/serial_protos.h>
#include "ShengGmu.h"
#include "GtsGpuCp94.h"
#include "NativeAdrenoSubmit.h"
extern "C" IOReturn gts_gpu_process_check105(uint32_t *,uint32_t *,uint64_t *,uint64_t *);
extern "C" volatile uint32_t native_adreno_cp_check[6];
extern "C" volatile uint32_t native_adreno_table_switches[8];
extern "C" void gts_gpu_cp_quarantine94(ShengGmuDevice *);
extern "C" void gts_gpu_render_start107(ShengGmuDevice *,const GtsCpIo94 *);
static bool gtsProcessAttempted105,gtsProcessEnabled105;
extern "C" bool gts_gpu_process_enabled105(void){return gtsProcessEnabled105;}
extern "C" void gts_gpu_process_start105(ShengGmuDevice *d,NativeAdrenoVm *vm,NativeAdrenoSubmit *driver,NativeAdrenoRing *ring,const GtsCpIo94 *io){
 if(gtsProcessAttempted105)return;gtsProcessAttempted105=true;
 if(!vm || !driver || !ring || !io || !io->healthy || io->healthy(io->cookie) || vm->objectCount()!=11 || driver->outstanding() || ring->outstanding() || ring->lastSubmitted()!=12 || ring->completedFence()!=12){kprintf("GTSPROCESS105 refused=preconditions\n");return;}
 kprintf("GTSPROCESS105 begin original-process-VM=1 cycles=2 CPU-table-switch=1 CP-table-switch=0 userspace-enabled=0 graphics=0\n");
 gtsProcessEnabled105=true;IOReturn status=0;unsigned completed=0;uint32_t step=0,live=~0u;uint64_t before=0,after=0;
 for(unsigned i=0;i<2;++i){
  for(unsigned j=0;j<6;++j)native_adreno_cp_check[j]=~0u;
  status=gts_gpu_process_check105(&step,&live,&before,&after);
  uint32_t fence=13+i;
  kprintf("GTSPROCESS105 cycle=%u status=%x step=%u live=%u before=%llx after=%llx create=%x probe=%x submit=%x wait=%x read=%x fence=%u\n",i,status,step,live,before,after,native_adreno_cp_check[0],native_adreno_cp_check[1],native_adreno_cp_check[2],native_adreno_cp_check[3],native_adreno_cp_check[4],native_adreno_cp_check[5]);
  if(status || step!=4 || live || before!=after || native_adreno_cp_check[0] || native_adreno_cp_check[1] || native_adreno_cp_check[2] || native_adreno_cp_check[3] || native_adreno_cp_check[4] || native_adreno_cp_check[5]!=fence || driver->outstanding() || ring->lastSubmitted()!=fence || ring->completedFence()!=fence || io->healthy(io->cookie)){if(!status)status=kIOReturnIOError;break;}
  ++completed;
 }
 gtsProcessEnabled105=false;
 kprintf("GTSPROCESS105 status=%x completed=%u live-vms=%u created=%u destroyed=%u cpu-switches=%u fence=%u/%u objects=%lu driver-outstanding=%lu userspace-enabled=0 Metal=0 graphics=0\n",status,completed,live,native_adreno_table_switches[2],native_adreno_table_switches[3],native_adreno_table_switches[1],ring->lastSubmitted(),ring->completedFence(),vm->objectCount(),driver->outstanding());
 if(status && d)gts_gpu_cp_quarantine94(d);
 else if(!status && completed==2)gts_gpu_render_start107(d,io);
}
