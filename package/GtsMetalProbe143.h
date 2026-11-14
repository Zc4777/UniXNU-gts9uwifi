#pragma once
#include <stddef.h>
#include <stdint.h>
struct GtsMetalResult143 {bool passed,retained,committed;unsigned pixels,guards;uint64_t status;};
extern "C" GtsMetalResult143 gtsRunMetal143(const void *,size_t,uint64_t,void (*)(const char *));
