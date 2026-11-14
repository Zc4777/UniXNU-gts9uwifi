#pragma once
#include <stddef.h>
#include <stdint.h>
struct GtsMetalResult142 {bool passed,retained,committed;unsigned pixels,guards;uint64_t status;};
extern "C" GtsMetalResult142 gtsRunMetal142(const void *,size_t,uint64_t,void (*)(const char *));
