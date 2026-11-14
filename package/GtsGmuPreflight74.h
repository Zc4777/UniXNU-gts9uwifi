// SPDX-License-Identifier: BSD-2-Clause-Patent
#ifndef GTS_GMU_PREFLIGHT74_H
#define GTS_GMU_PREFLIGHT74_H
#include "ShengGmuVotes.h"
#include "AdrenoFirmware.h"
#include "NativeAdrenoSha256.h"
#include "GtsGmuFirmware177.h"
// CPU-only preparation. This never writes MMIO, shared GMU storage or HFI queues.
// chip_id is the selected board profile, not a claim of live silicon discovery.
struct GtsGmuPreflight74 {
 AdrenoHfiStartupConfig startup;
 AdrenoFirmwareBlock blocks[32];
 size_t blockCount;
 uint8_t digest[32];
};
static unsigned gtsPrepare74(const ShengGmuVoteInputs *inputs,const uint8_t *firmware,size_t bytes,GtsGmuPreflight74 *out){
 if(!inputs || !firmware || !out || bytes!=GtsGmuBytes177)return 1;
 NativeAdrenoSha256::hash(firmware,bytes,out->digest);
 for(unsigned i=0;i<32;++i)if(out->digest[i]!=gtsGmuDigest177[i])return 2;
 const AdrenoFirmwareRegion regions[]={{0,0x4000,1},{0x4000,0xffc000,2},{0x10004000,0x4000,3}};
 if(AdrenoFirmwarePlanGmu(firmware,bytes,regions,3,out->blocks,32,&out->blockCount)!=AdrenoFirmwareSuccess || out->blockCount!=15)return 3;
 if(inputs->enable_acd || inputs->enable_ifpc)return 4;
 if(ShengGmuBuildStartup(inputs,&out->startup)!=AdrenoHfiStartupSuccess)return 5;
 const AdrenoHfiStartupStage stages[]={AdrenoHfiStagePerformance,AdrenoHfiStageBandwidth,AdrenoHfiStageCoreStart,AdrenoHfiStageStart};
 uint32_t payload[159],id;size_t words;
 for(unsigned i=0;i<4;++i)if(AdrenoHfiStartupEncode(&out->startup,stages[i],&id,payload,159,&words)!=AdrenoHfiStartupSuccess)return 6;
 return 0;
}
#endif
