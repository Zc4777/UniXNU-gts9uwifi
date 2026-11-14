#pragma once
#include <stddef.h>
#include <stdint.h>
struct GtsMetalResult140 {bool passed,retained,committed;unsigned pixels,guards;uint64_t status;};
extern "C" GtsMetalResult140 gtsRunMetal140(const void *,size_t,uint64_t,void (*)(const char *));
