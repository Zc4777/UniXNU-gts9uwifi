// SPDX-License-Identifier: BSD-2-Clause-Patent
#include "GtsGpuStage85.h"
extern "C" unsigned gts_gpu_decode86(const char *encoded,size_t characters,size_t bytes,const uint8_t expected[32],
 uint8_t *out,size_t capacity,GtsGpuFirmwareResult86 *result){
 return gtsGpuDecode86(encoded,characters,bytes,expected,out,capacity,result);
}
extern "C" unsigned gts_gpu_stage86(const uint8_t *image,size_t bytes,const uint8_t expected[32],
 const GtsGpuView85 &view,int (*healthy)(void *),void *cookie,GtsGpuStageResult85 *result){
 return gtsGpuStage85(image,bytes,expected,view,healthy,cookie,result);
}
