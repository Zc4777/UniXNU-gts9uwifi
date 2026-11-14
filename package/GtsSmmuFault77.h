// SPDX-License-Identifier: BSD-2-Clause-Patent
#ifndef GTS_SMMU_FAULT77_H
#define GTS_SMMU_FAULT77_H
#include <stdint.h>
// Same fault set as ArmSmmu4KProgram.c and the pinned Linux ARM_SMMU_CB_FSR_FAULT.
// FSR[10:9] is FORMAT, including observed 0x400. It is not a pending fault.
static constexpr uint32_t GtsSmmuFaultMask77=UINT32_C(0xc00001fe);
static constexpr uint32_t gtsSmmuFaults77(uint32_t fsr){return fsr&GtsSmmuFaultMask77;}
static constexpr unsigned gtsSmmuFormat77(uint32_t fsr){return (fsr>>9)&3u;}
#endif
