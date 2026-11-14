// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
#include <stdint.h>
#include <stddef.h>
struct GtsWifiDma178 {uint8_t *cpu;uint64_t iova;size_t bytes;};
extern "C" int gts_wifi_dma_prepare178(GtsWifiDma178 *);
extern "C" int gts_wifi_dma_observe178(bool full);
extern "C" void gts_wifi_dma_sync178(uint64_t,size_t,int);
extern "C" bool gts_wifi_dma_failed178(void);
extern "C" void gts_wifi_quiesce178(void);
