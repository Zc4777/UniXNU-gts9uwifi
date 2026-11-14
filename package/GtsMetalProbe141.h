#pragma once
#include <stddef.h>
#include <stdint.h>
struct GtsMetalResult141 {bool passed,retained,committed;unsigned pixels,guards;uint64_t status;};
extern "C" GtsMetalResult141 gtsRunMetal141(const void *,size_t,uint64_t,void (*)(const char *));
