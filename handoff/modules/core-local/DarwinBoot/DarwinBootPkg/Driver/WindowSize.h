// SPDX-License-Identifier: BSD-2-Clause-Patent
#ifndef DARWINBOOT_WINDOW_SIZE_H
#define DARWINBOOT_WINDOW_SIZE_H
// Capacity is never proof of RAM: caller must allocate real conventional pages.
static inline int DarwinWindowSizeValid(unsigned long long size) {
  return size >= 0x10000000ULL && size <= 0x300000000ULL && !(size & 0x1fffffULL);
}
// Large-memory requests are a ceiling. Preserve exact allocation for <=8GiB.
static inline unsigned long long DarwinWindowBytes(unsigned long long start,
 unsigned long long end, unsigned long long requested) {
 if (!DarwinWindowSizeValid(requested) || end < start) return 0;
 unsigned long long available=(end-start)&~0x1fffffULL;
 if (requested<=0x200000000ULL) return available>=requested?requested:0;
 unsigned long long result=available<requested?available:requested;
 return result>=0x10000000ULL?result:0;
}
#endif
