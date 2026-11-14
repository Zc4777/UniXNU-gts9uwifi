// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
#include "AdrenoHfiStartup.h"
#include "ShengGmuVotes.h"

// These indices name entries in the stock SM-X910 OPP table.
struct GtsGpuOperatingPoint163 {
    unsigned perf;
    unsigned bandwidth;
    uint64_t hz;
};

static inline bool gtsGpuOperatingPoint163(const AdrenoHfiStartupConfig *config,
                                          GtsGpuOperatingPoint163 *point)
{
    constexpr unsigned perf = 5;
    constexpr unsigned bandwidth = 2;
    constexpr uint64_t hz = 475000000;
    if (!config || !point || config->gpu_count != 10 ||
        config->gpu[perf].hz != hz || config->bandwidth_count <= bandwidth ||
        config->enable_ifpc || config->acd_count)
        return false;

    unsigned stockBandwidth = 0;
    if (ShengGmuPerfVote(perf, &stockBandwidth) != perf ||
        stockBandwidth != bandwidth)
        return false;

    *point = {perf, bandwidth, hz};
    return true;
}
