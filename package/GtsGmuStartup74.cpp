// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <IOKit/IOLib.h>
#include <console/serial_protos.h>
#include "NativeAdrenoGmuContext.h"
#include "GtsGmuPreflight74.h"
#include "GtsGmuValidated76.h"
#include "GtsGpuFirmware86.h"
extern "C" const ShengGmuVoteInputs *gts_gmu_resources_inputs73(void);
static GtsGmuPreflight74 gtsPrepared74;
static bool gtsAttempted74,gtsFirmwareReady76;
static GtsGmuValidated76 gtsValidated76={nullptr,GtsGmuBytes177,gtsPrepared74.blocks,15};
static uint8_t *gtsGmuOwned177;
extern "C" const GtsGmuValidated76 *gts_gmu_validated76(void){return gtsFirmwareReady76?&gtsValidated76:nullptr;}
extern "C" const AdrenoHfiStartupConfig *gts_gmu_startup_config83(void){return gtsFirmwareReady76?&gtsPrepared74.startup:nullptr;}
extern "C" void gts_gmu_startup_prepare74(void){
 if(gtsAttempted74)return;gtsAttempted74=true;
 const ShengGmuVoteInputs *found=gts_gmu_resources_inputs73();
 NativeAdrenoGmuPayload mapped[5]={};
 if(!found || NativeAdrenoGmuContextPayloads(mapped)){kprintf("GTSSTART74 refused=missing-context-or-command-db\n");return;}
 ShengGmuVoteInputs inputs=*found;inputs.chip_id=0x43050a01;inputs.enable_acd=inputs.enable_ifpc=0;
 gtsGmuOwned177=static_cast<uint8_t *>(IOMallocData(GtsGmuBytes177));
 if(!gtsGmuOwned177){kprintf("GTSGMU177 refused=allocation\n");return;}
 GtsGpuFirmwareResult86 decoded={};
 unsigned decode=gts_gpu_decode86(gtsGmuHex177,sizeof(gtsGmuHex177)-1,GtsGmuBytes177,gtsGmuDigest177,gtsGmuOwned177,GtsGmuBytes177,&decoded);
 kprintf("GTSGMU177 decode=%u verified=%u bytes=%llu bad-char=%llu pair=%x source=%p owned=%p sha=%02x%02x%02x%02x\n",decode,decoded.verified,(uint64_t)decoded.decoded,(uint64_t)decoded.bad_character,decoded.observed_pair,gtsGmuHex177,gtsGmuOwned177,decoded.digest[0],decoded.digest[1],decoded.digest[2],decoded.digest[3]);
 if(decode || !decoded.verified)return;
 gtsValidated76.firmware=gtsGmuOwned177;
 unsigned status=gtsPrepare74(&inputs,gtsGmuOwned177,GtsGmuBytes177,&gtsPrepared74);
 kprintf("GTSSTART74 preflight-status=%u firmware-bytes=%llu blocks=%llu source=SM-X910-XXS5CYG1 reset-release=0\n",status,(uint64_t)GtsGmuBytes177,(uint64_t)gtsPrepared74.blockCount);
 if(status)return;gtsFirmwareReady76=true;
 const auto &c=gtsPrepared74.startup;
 kprintf("GTSSTART74 tables gpu=%u gmu=%u bandwidth=%u cnoc=%u ddr=%u acd=%u ifpc=%u expected-profile=43050a01\n",c.gpu_count,c.gmu_count,c.bandwidth_count,c.cnoc_count,c.ddr_count,c.acd_count,c.enable_ifpc);
 for(unsigned i=0;i<c.gpu_count;++i)kprintf("GTSSTART74 gpu-level=%u hz=%llu arc=%x\n",i,c.gpu[i].hz,c.gpu[i].vote);
 for(unsigned i=0;i<c.gmu_count;++i)kprintf("GTSSTART74 gmu-level=%u hz=%llu arc=%x\n",i,c.gmu[i].hz,c.gmu[i].vote);
 const AdrenoHfiStartupStage stages[]={AdrenoHfiStagePerformance,AdrenoHfiStageBandwidth,AdrenoHfiStageCoreStart,AdrenoHfiStageStart};
 for(unsigned i=0;i<4;++i){uint32_t payload[159]={},id=0;size_t words=0;
  AdrenoHfiStartupEncode(&c,stages[i],&id,payload,159,&words);
  uint8_t digest[32];NativeAdrenoSha256::hash(reinterpret_cast<const uint8_t *>(payload),words*4,digest);
  kprintf("GTSSTART74 encoded-stage=%u command=%u payload-words=%llu sha-prefix=%02x%02x%02x%02x published=0\n",stages[i],id,(uint64_t)words,digest[0],digest[1],digest[2],digest[3]);
 }
 kprintf("GTSSTART74 prepared=1 power-votes-issued=0 firmware-started=0 acceleration=0 pending=rpmh-fault-handling-coherency\n");
 // Immutable firmware and prepared tables remain owned. The proven display path continues.
}
