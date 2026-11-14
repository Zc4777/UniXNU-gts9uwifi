// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
#include "NativeAdrenoABI.h"
#include <string.h>
static constexpr uint64_t GtsDesktopVa144=2ull*1024*1024*1024;
// Match the scoped native client's advertised max_bo_bytes. New Metal requests
// 80MiB BOs; the former 64MiB board filter rejected them before core allocation.
// The native VM and allocator still validate alignment, range and memory limits.
static constexpr uint64_t GtsDesktopBo144=GtsDesktopVa144;
static inline bool gtsDesktopName144(const char *name){return name&&!strcmp(name,"backboardd");}
// proc_selfname uses a 16-byte process name; the plugin uses the full name.
static inline bool gtsSettingsGpuName157(const char *name) {
 return name && (!strcmp(name,"Preferences") || !strcmp(name,"iconservicesagen") || !strcmp(name,"iconservicesagent"));
}
static inline bool gtsMetalClientName157(const char *name) {
 return gtsDesktopName144(name) || gtsSettingsGpuName157(name);
}
static inline bool gtsDesktopMethod144(uint32_t method,const void *input,size_t size,size_t output) {
 if(method==NativeAdrenoMethodBoAlloc){if(!input||size!=sizeof(NativeAdrenoAbiBoAlloc)||output!=sizeof(NativeAdrenoAbiBoAllocReply))return false;auto &r=*static_cast<const NativeAdrenoAbiBoAlloc*>(input);return r.bytes&&!(r.bytes&4095)&&r.bytes<=GtsDesktopBo144&&r.align_log2>=12&&r.align_log2<=24&&r.contiguous<=1;}
 if(method==NativeAdrenoMethodBoImport){if(!input||size!=sizeof(NativeAdrenoAbiBoImport)||output!=sizeof(NativeAdrenoAbiBoAllocReply))return false;auto &r=*static_cast<const NativeAdrenoAbiBoImport*>(input);return r.address>=0x100000000ull&&r.address<(1ull<<39)&&r.bytes&&r.bytes<=GtsDesktopBo144&&!((r.address|r.bytes)&4095)&&r.bytes<=(1ull<<39)-r.address;}
 // Match the upstream dispatch contract: fixed wire sizes at this entry.
 // The core checks count, reserved flags, queue, each live BO's ownership and
 // mapped extent, permissions and CP length. It consumes only buffer_count
 // entries; unused array storage is not another command or a permission grant.
 if(method==NativeAdrenoMethodSubmit)
  return input && size==sizeof(NativeAdrenoAbiSubmit) && output==sizeof(NativeAdrenoAbiSubmitReply);
 if(method==NativeAdrenoMethodBoMap){if(!input||size!=sizeof(NativeAdrenoAbiBoMap)||output!=sizeof(NativeAdrenoAbiBoMapReply))return false;auto&r=*static_cast<const NativeAdrenoAbiBoMap*>(input);return r.handle&&r.iova>=0x100000000ull&&r.iova<0x100000000ull+GtsDesktopVa144&&!(r.iova&4095)&&(r.permissions==1||r.permissions==3)&&!r.writeback&&r.shareability==2&&!r.reserved;}
 if(method==NativeAdrenoMethodWaitFence){if(!input||size!=sizeof(NativeAdrenoAbiWaitFence)||output)return false;auto&r=*static_cast<const NativeAdrenoAbiWaitFence*>(input);return r.fence>=24&&r.fence<=UINT32_MAX&&r.timeout_ns<=2000000000ull;}
 // Exact wire validation for these original operations remains in the native core.
 return method==NativeAdrenoMethodQuery||method==NativeAdrenoMethodGetDeviceInfo||method==NativeAdrenoMethodGetStatus||method==NativeAdrenoMethodGetTimestamp||method==NativeAdrenoMethodBoCpuMap||method==NativeAdrenoMethodBoCpuUnmap||method==NativeAdrenoMethodBoFree||method==NativeAdrenoMethodSetMetadata||method==NativeAdrenoMethodGetMetadata||method==NativeAdrenoMethodCreateQueue||method==NativeAdrenoMethodCloseQueue||method==NativeAdrenoMethodSetPriority||method==NativeAdrenoMethodNote;
}

// Observe the old board predicate without using it to admit GPU work. Native
// validation still has to succeed. Flags are documented in v204's change note.
static inline uint32_t gtsSubmitLegacy204(const NativeAdrenoAbiSubmit &r,uint32_t *bad)
{
 uint32_t flags=0;*bad=UINT32_MAX;
 if(!r.buffer_count||r.buffer_count>NativeAdrenoAbiMaxBuffers)flags|=1;
 if(r.reserved)flags|=2;
 if(r.wait_timeout_ns>2000000000ull)flags|=4;
 const uint64_t start=0x100000000ull,end=start+GtsDesktopVa144;
 for(unsigned i=0;i<NativeAdrenoAbiMaxBuffers;++i){
  const auto &b=r.buffers[i];uint32_t here=0;
  if(i>=r.buffer_count){if(b.handle||b.iova||b.bytes)here|=8;}
  else {
   if(!b.handle)here|=16;if(!b.bytes)here|=32;
   if(b.iova&3)here|=64;if(b.bytes&3)here|=128;
   if(b.iova<start)here|=256;
   else if(b.iova>=end)here|=512;
   else if(b.bytes>end-b.iova)here|=1024;
  }
  if(here && *bad==UINT32_MAX)*bad=i;
  flags|=here;
 }
 return flags;
}
