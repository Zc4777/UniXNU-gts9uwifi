// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <IOKit/IODeviceMemory.h>
#include <IOKit/IOLib.h>
#include <console/serial_protos.h>
#include "NativeAdrenoGmuContext.h"
// Only the official GMU context subset is linked. No accelerator service, firmware release or GPU commands.
// The caller has observed clocks ready, CM3 reset=1, HFI=0, RSC idle, no retention, GX off and no streams.
static IOMemoryMap *gtsGmuSmmuMap72;
static bool gtsGmuAttempted72;
static void gtsGmuProgress72(uint32_t step){kprintf("GTSGMU72 context-step=%u bank=1 asid=1 slot=2 sid=5\n",step);}
extern "C" void gts_gmu_context72(unsigned idle,unsigned streams,uint32_t id0,uint32_t id1,uint32_t id2){
 if(!idle || streams || id0!=0x4c017e18 || id1!=0x40000016 || id2!=0x5511 || gtsGmuAttempted72){
  kprintf("GTSGMU72 refused idle=%u streams=%u id=%x/%x/%x attempted=%u\n",idle,streams,id0,id1,id2,gtsGmuAttempted72);return;
 }
 gtsGmuAttempted72=true;
 IODeviceMemory *memory=IODeviceMemory::withRange(0x3da0000,0x40000);
 gtsGmuSmmuMap72=memory?memory->map(kIOMapAnywhere|kIOMapInhibitCache):nullptr;OSSafeReleaseNULL(memory);
 if(!gtsGmuSmmuMap72){kprintf("GTSGMU72 mapping-failed=1\n");return;}
 auto mmio=reinterpret_cast<volatile uint8_t *>(gtsGmuSmmuMap72->getVirtualAddress());
 NativeAdrenoGmuContextReport r={};
 IOReturn status=NativeAdrenoGmuContextBringup(mmio,0x40000,1,1,2,5,gtsGmuProgress72,&r);
 kprintf("GTSGMU72 context-status=%x step=%u program-phase=%u writes=%u enabled=%u verified=%u route-phase=%u route-status=%u routes=%u spans=%u output-bits=%u\n",status,r.step,r.program_phase,r.program_writes,r.program_enabled,r.program_readback_valid,r.route_phase,r.route_status,r.routes_verified,r.spans,r.output_bits);
 kprintf("GTSGMU72 readback smr=%x s2cr=%x cbar=%x sctlr=%x ttbr0=%llx mismatch=%x tcr=%x tcr2=%x program-status=%u resources-retained=1\n",r.smr,r.s2cr,r.cbar,r.sctlr,r.ttbr0,r.mismatch,r.image.tcr,r.image.tcr2,r.program_status);
 if(status || r.step!=NativeAdrenoGmuContext::Ready)return;
 NativeAdrenoGmuPayload payloads[5]={};IOReturn payloadStatus=NativeAdrenoGmuContextPayloads(payloads);
 kprintf("GTSGMU72 payload-status=%x firmware-started=0 acceleration=0\n",payloadStatus);
 if(!payloadStatus)for(unsigned i=0;i<5;++i)kprintf("GTSGMU72 payload=%u physical=%llx bytes=%llx iova=%llx\n",i,payloads[i].physical,payloads[i].bytes,payloads[i].iova);
 // Keep the full SMMU mapping, context, page tables and all five buffers alive on success AND failure.
}
