// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
#include <stdint.h>
#include <stddef.h>
struct GtsWifiDma177 {uint8_t *cpu;uint64_t iova;size_t bytes;};
extern "C" int gts_wifi_dma_prepare177(GtsWifiDma177 *);
extern "C" int gts_wifi_dma_observe177(void);
extern "C" void gts_wifi_dma_sync177(uint64_t,size_t,int);
