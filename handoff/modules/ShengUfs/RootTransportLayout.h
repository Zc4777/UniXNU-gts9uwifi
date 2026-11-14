// SPDX-License-Identifier: BSD-2-Clause-Patent
enum : uint32_t {
  kTaskOffset = 1024, // 1KiB-aligned, eight 80-byte UTMRDs fit before UCD.
  kUcdOffset = 4096,
  kRspOffset = 512,
  kPrdtOffset = 1024,
  kDataOffset = 8192,
  kDataMax = 131072,
  kDmaBytes = kDataOffset + kDataMax,
};
static_assert (kUcdOffset % 4096 == 0, "UCD must be page aligned");
static_assert (kRspOffset % 4 == 0 && kPrdtOffset % 4 == 0, "UTRD offsets are DWORD units");
static_assert (kRspOffset + 512 <= kPrdtOffset, "response must not overlap PRDT");
static_assert (kUcdOffset + kPrdtOffset + 16 <= kDataOffset, "PRDT must precede data");
static_assert (kDataOffset + kDataMax == kDmaBytes, "DMA extent must contain data");

static_assert(kTaskOffset % 1024 == 0 && kTaskOffset + 8*80 <= kUcdOffset, "owned task list extent");
