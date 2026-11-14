// Pinned A740 offsets and SM8550 UBWC layout, write/read per pipe; restore PIPE_NONE.
#pragma once
#include <stdint.h>
static const uint32_t gtsLayoutWrites93[][2] __attribute__((section("__DATA,__gts_layout93"),aligned(4096),used))={
{0x8e08u,0x816u}, // RB_NC_MODE_CNTL
{0xb604u,0x6u}, // TPL1_NC_MODE_CNTL
{0xae02u,0x26u}, // SP_NC_MODE_CNTL
{0xa00u,0x1000u}, // CP_APERTURE_CNTL_HOST
{0x8602u,0x60u}, // GRAS_NC_MODE_CNTL
{0xa00u,0x2000u}, // CP_APERTURE_CNTL_HOST
{0x8602u,0x60u}, // GRAS_NC_MODE_CNTL
{0xa00u,0x0u}, // CP_APERTURE_CNTL_HOST
{0xe01u,0x600000u}, // UCHE_MODE_CNTL
{0x534u,0x1u}, // RBBM_NC_MODE_CNTL
};
