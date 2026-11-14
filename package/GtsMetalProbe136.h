#pragma once
#include <stddef.h>
#include <stdint.h>
struct GtsMetalResult136 {bool passed,retained,committed;unsigned pixels,guards;uint64_t status;};
extern "C" GtsMetalResult136 gtsRunMetal136(const void *,size_t,uint64_t,void (*)(const char *));
