// SPDX-License-Identifier: BSD-2-Clause-Patent
#ifndef GTS_GMU_SHARED75_H
#define GTS_GMU_SHARED75_H
#include <IOKit/IOTypes.h>
#include <stdint.h>
#include <stddef.h>
struct GtsGmuCpuPayload75 {void *cpu;uint64_t physical,bytes,iova;};
// An export is valid only while the GMU remains stopped and the caller owns its context.
// It verifies the original owning allocation, WC flag and every page's native pmap attribute.
extern "C" IOReturn gts_gmu_cpu_payloads75(GtsGmuCpuPayload75 out[5]);
#endif
