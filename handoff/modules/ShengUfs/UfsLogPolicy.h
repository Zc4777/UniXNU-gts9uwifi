// SPDX-License-Identifier: BSD-2-Clause-Patent
#ifndef SHENG_UFS_LOG_POLICY_H
#define SHENG_UFS_LOG_POLICY_H
#include <stdint.h>
// Called while the transport lock owns the command counter. Keep initial
// bring-up samples and every transport failure or >=10ms command visible.
static inline bool ufsTransferShouldLog(uint32_t sequence, bool completed,
 uint32_t ocs, uint64_t elapsedNs) {
 return !completed || ocs != 0 || elapsedNs >= 10000000ULL ||
   sequence <= 32 || (sequence & 4095U) == 0;
}
#endif
