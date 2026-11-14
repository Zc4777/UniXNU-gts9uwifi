// SPDX-License-Identifier: BSD-2-Clause-Patent
#ifndef ARMCPU_STARTUP_PLAN_H
#define ARMCPU_STARTUP_PLAN_H
#include <stdint.h>
// Publish each registered nub before marking it ready. Exactly one worker may
// start, only after every enabled secondary has registered.
struct ArmCpuStartupPlan {
  uint32_t ready = 0;
  uint32_t claimed = 0;
  bool registerCore(uint32_t id, uint32_t count, uint32_t boot) {
    if (count < 2 || count > 8 || boot >= count || id >= count || id == boot) return false;
    const uint32_t expected = ((1U << count) - 1U) & ~(1U << boot);
    uint32_t mask = __atomic_fetch_or(&ready, 1U << id, __ATOMIC_ACQ_REL) | (1U << id);
    if ((mask & expected) != expected) return false;
    uint32_t zero = 0;
    return __atomic_compare_exchange_n(&claimed, &zero, 1U, false, __ATOMIC_ACQ_REL, __ATOMIC_ACQUIRE);
  }
};
#endif
