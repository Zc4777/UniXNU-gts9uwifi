// SPDX-License-Identifier: BSD-2-Clause-Patent
#ifndef GTS_GMU_VALIDATED76_H
#define GTS_GMU_VALIDATED76_H
#include "AdrenoFirmware.h"
// Only published after the canonical Samsung firmware/hash/plan/HFI preparation succeeded.
// Descriptor, image and blocks are immutable and owned for the rest of this boot.
struct GtsGmuValidated76 {const uint8_t *firmware;size_t bytes;const AdrenoFirmwareBlock *blocks;size_t count;};
extern "C" const GtsGmuValidated76 *gts_gmu_validated76(void);
static const uint8_t gtsExpectedSha76[]={0x1a,0x2a,0x41,0x9c,0x39,0x4,0x6d,0x31,0x41,0xfc,0x5f,0xed,0x5a,0xa7,0xf9,0x71,0xde,0x2d,0xb4,0xc,0xc7,0xa1,0xd8,0x96,0x93,0xc3,0xe2,0x6f,0xad,0x64,0xdd,0x98};
#endif
