// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
#include <stdint.h>

// Adapted from UniXNU-sheng GpuPowerProbe.cpp at abfc15a6e0.
// Only the default single-window policy is used. The frequencies come from
// the Samsung SM-X910 OPP table and are checked against the GMU startup table.
namespace GtsGpuDcvs {
constexpr uint32_t MHz[] = {0, 220, 295, 348, 401, 475, 550, 615, 680};
constexpr unsigned Floor = 1;
constexpr unsigned Top = 8;

struct Policy {
    uint64_t lastWorkUs = 0;
    uint64_t busyRunUs = 0;
    uint64_t wakeUntilUs = 0;
    uint64_t touchUntilUs = 0;
    unsigned quietWindows = 0;
    bool holdAfterRise = false;
    bool rested = false;
};

enum Reason : unsigned { Keep, Saturated, Load, StepDown, Idle, Touch, Wake };

struct Decision {
    unsigned level;
    Reason reason;
};

static inline unsigned levelFor(uint64_t mhz)
{
    unsigned level = Floor;
    while (level < Top && MHz[level] < mhz)
        ++level;
    return level;
}

static inline Decision sample(Policy &state, unsigned current, uint64_t nowUs,
                              uint64_t elapsedUs, uint64_t busyUs,
                              bool ringPending, bool touch)
{
    if (!elapsedUs || current < Floor || current > Top)
        return {current, Keep};
    if (busyUs > elapsedUs)
        busyUs = elapsedUs;
    const bool active = busyUs * 100 >= elapsedUs || ringPending;
    state.busyRunUs = busyUs * 100 >= elapsedUs * 95 ? state.busyRunUs + elapsedUs : 0;
    const uint64_t need = busyUs * MHz[current] * 2 / elapsedUs;
    const unsigned loadLevel = levelFor(need * 11 / 10);
    Decision result = {current, Keep};

    if (busyUs * 100 > elapsedUs * 85 || state.busyRunUs >= 50000) {
        result = {Top, Saturated};
    } else if (loadLevel > current) {
        result = {loadLevel, Load};
    } else if (active && current > Floor && need * 10 <= MHz[current - 1] * 8) {
        if (++state.quietWindows >= 4u + unsigned(state.holdAfterRise))
            result = {current - 1, StepDown};
    } else {
        state.quietWindows = 0;
    }

    if (!active && nowUs - state.lastWorkUs >= 80000) {
        state.rested = true;
        result = {Floor, Idle};
    }
    if (active) {
        state.lastWorkUs = nowUs;
        if (state.rested) {
            state.rested = false;
            state.wakeUntilUs = nowUs + 50000;
        }
    }
    // A touch requests a brief interactive floor, not one second at maximum.
    // Sustained measured work still selects Top through Saturated/Load above.
    if (touch)
        state.touchUntilUs = nowUs + 80000;
    if (nowUs < state.touchUntilUs && result.level < 5)
        return {5, Touch};
    if (nowUs < state.wakeUntilUs) {
        const unsigned wake = 4; // Fixed 401 MHz wake floor; never compound the last vote.
        if (result.level < wake)
            return {wake, Wake};
    }
    return result;
}

static inline void accepted(Policy &state, unsigned from, unsigned to)
{
    state.holdAfterRise = to > from;
    state.quietWindows = 0;
}
}
