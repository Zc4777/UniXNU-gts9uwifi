#pragma once
#include <stddef.h>
#include <stdint.h>
struct GtsMetalResult137 {bool passed,retained,committed;unsigned pixels,guards;uint64_t status;};
extern "C" GtsMetalResult137 gtsRunMetal137(const void *,size_t,uint64_t,void (*)(const char *));
