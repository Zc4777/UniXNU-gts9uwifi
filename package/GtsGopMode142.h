// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
#include "NativeGOPWire.h"
static_assert(sizeof(NGPMode)==40,"Mode-only owner admission wire");
static inline bool gtsModeValid142(const NGPMode &mode) {
 return mode.version==NGP_VERSION && mode.format==NGP_BGRX8888 && mode.width && mode.height && mode.width<=16384 && mode.height<=16384 && mode.stride>=mode.width*4 && !(mode.stride&3) && mode.stride<=UINT64_MAX/mode.height && mode.bytes==mode.stride*mode.height && mode.bytes<=268435456;
}
