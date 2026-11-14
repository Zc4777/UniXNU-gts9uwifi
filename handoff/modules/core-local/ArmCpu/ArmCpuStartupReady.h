// SPDX-License-Identifier: BSD-2-Clause-Patent
#ifndef ARMCPU_STARTUP_READY_H
#define ARMCPU_STARTUP_READY_H
#include <stdint.h>
static inline bool armcpuStartupReady(uint32_t step, uint32_t failure,
 int32_t psci, uint32_t ipis, uint32_t timers) {
  return step >= 7 && failure == 0 && psci == 0 && ipis != 0 && timers != 0;
}
#endif
