// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <IOKit/IODeviceMemory.h>
#include <IOKit/IOLib.h>
#include <console/serial_protos.h>
#include "GtsRpmhStage80.h"
#include "ShengGmuVotes.h"
extern "C" int gts_gmu_rail_addresses80(uint32_t *,uint32_t *);
extern "C" const ShengGmuVoteInputs *gts_gmu_resources_inputs73(void);
extern "C" void gts_rpmh_vote81(void);
static IOMemoryMap *gtsRpmhStageMap80;
static GtsRpmhStageResult80 gtsRpmhStageResult80;
static bool gtsRpmhAttempted80;
static int gtsRpmhRead80(void *,uint32_t at,uint32_t *v){
 if(!v || at%4 || at>0x10000-4 || !gtsRpmhStageMap80)return -1;
 auto base=reinterpret_cast<volatile const uint32_t *>(gtsRpmhStageMap80->getVirtualAddress());
 __asm__ volatile("dsb sy":::"memory");*v=base[at/4];__asm__ volatile("dsb sy":::"memory");return 0;
}
static int gtsRpmhWrite80(void *,uint32_t at,uint32_t v){
 if(!gtsRpmhStageMap80 || !gtsRpmhScratchAllowed80(at))return -1;
 auto base=reinterpret_cast<volatile uint32_t *>(gtsRpmhStageMap80->getVirtualAddress());base[at/4]=v;__asm__ volatile("dsb sy":::"memory");return 0;
}
static int gtsRpmhBarrier80(void *){__asm__ volatile("dsb sy":::"memory");return 0;}
static unsigned gtsRailCorner80(const ShengGmuAux &aux,unsigned level){
 if(!aux.data || !aux.bytes || aux.bytes%2 || aux.bytes>32)return 0;
 for(unsigned i=0;i<aux.bytes/2;++i){unsigned v=aux.data[2*i]|unsigned(aux.data[2*i+1])<<8;if(v>=level)return i;}return 0;
}
extern "C" void gts_rpmh_stage80(void){
 if(gtsRpmhAttempted80)return;gtsRpmhAttempted80=true;
 uint32_t mx=0,cx=0;const auto inputs=gts_gmu_resources_inputs73();
 if(!inputs || gts_gmu_rail_addresses80(&mx,&cx)){kprintf("GTSVOTE80 refused=rail-addresses\n");return;}
 // GMU boot 200 MHz => RPMH SVS level64 in pinned SM8550 OPP. Only stage; never execute the requests.
 const unsigned mxCorner=gtsRailCorner80(inputs->mx,64),cxCorner=gtsRailCorner80(inputs->cx,64);
 if(!mxCorner || !cxCorner){kprintf("GTSVOTE80 refused=rail-corners\n");return;}
 IODeviceMemory *memory=IODeviceMemory::withRange(0x17a20000,0x10000);
 gtsRpmhStageMap80=memory?memory->map(kIOMapAnywhere|kIOMapInhibitCache):nullptr;OSSafeReleaseNULL(memory);
 if(!gtsRpmhStageMap80){kprintf("GTSVOTE80 refused=mapping\n");return;}
 GtsRpmhStageIo80 io={nullptr,gtsRpmhRead80,gtsRpmhWrite80,gtsRpmhBarrier80};GtsRpmhRequest80 requests[2]={{mx,mxCorner},{cx,cxCorner}};
 unsigned status=gtsRpmhStage80(&io,requests,&gtsRpmhStageResult80);const auto &r=gtsRpmhStageResult80;
 kprintf("GTSVOTE80 status=%u phase=%u writes=%u mutated=%u restored=%u verified=%u ownership-lost=%u tcs=2 mx=%x/%u cx=%x/%u triggered=0 power-votes-issued=0 firmware-started=0 acceleration=0\n",status,r.phase,r.writes,r.mutated,r.restored,r.verified,r.ownership_lost,mx,mxCorner,cx,cxCorner);
 if(!status && r.verified && r.restored && !r.ownership_lost)gts_rpmh_vote81();
 // Mapping retained. Failure never authorizes clearing IRQ/control or another TCS.
}
