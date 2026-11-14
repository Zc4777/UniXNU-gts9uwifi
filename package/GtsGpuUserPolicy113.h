// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
#include "NativeAdrenoABI.h"
#include "GtsScanoutLimits143.h"
#include <stddef.h>
#include <string.h>
// Bounded persistent-owner submission qualification. No generic Metal device.
static constexpr unsigned GtsUserCycles121=32;
static constexpr unsigned GtsUserSubmissions121=3*GtsUserCycles121;
static constexpr unsigned GtsRuntimeSubmissions127=8;
static inline bool gtsUserName113(const char *name) {return name && !strcmp(name,"gtsgpuprobe113");}
// Three successful opens: qualification, runtime physical discovery, logical device.
static constexpr unsigned GtsUserOpenLimit123=3;
static constexpr uint64_t GtsUserVaBytes125=16ull*1024*1024;
static constexpr uint64_t GtsUserScatteredBoBytes125=4ull*1024*1024;
static inline bool gtsUserTextType123(uint32_t type) {
 return type==0x41477ff0u || type==0x41477ff1u || (type>=0x41477020u && type<=0x4147707eu);
}
static inline bool gtsUserMarker113(uint32_t type) {return type>=0x41471130 && type<=0x4147113f;}
static inline bool gtsUserMethod113(uint32_t m,const void *in,size_t size,size_t out,unsigned issued) {
 switch(m) {
 // Mode-only presenter admission: no wait, complete, scanout or new opens.
 case 0x7000:return issued>=GtsUserSubmissions121 && issued<GtsUserSubmissions121+GtsRuntimeSubmissions127 && !size && out==40;
 case NativeAdrenoMethodQuery:return !size && out==sizeof(NativeAdrenoAbiParams);
 case NativeAdrenoMethodGetDeviceInfo:return !size && out==sizeof(NativeAdrenoAbiDeviceInfo);
 case NativeAdrenoMethodGetStatus:return !size && out==sizeof(NativeAdrenoAbiStatus);
 case NativeAdrenoMethodGetTimestamp:return !size && out==sizeof(NativeAdrenoAbiTimestamp);
 case NativeAdrenoMethodBoAlloc: {
  if(!in || size!=sizeof(NativeAdrenoAbiBoAlloc) || out!=sizeof(NativeAdrenoAbiBoAllocReply))return false;
  const auto &r=*static_cast<const NativeAdrenoAbiBoAlloc *>(in);
  return r.bytes && !(r.bytes&4095) && r.align_log2==12 && ((r.contiguous==1 && r.bytes<=131072) || (r.contiguous==0 && r.bytes<=GtsUserScatteredBoBytes125));
 }
 // Bounded surface import only after the original96 qualification jobs.
 // The publisher supplies current_task(); importTask pins and verifies that
 // task's actual pages. This record never contains a physical address.
 case NativeAdrenoMethodBoImport: {
  if(issued<GtsUserSubmissions121 || issued>=GtsUserSubmissions121+GtsRuntimeSubmissions127 || !in || size!=sizeof(NativeAdrenoAbiBoImport) || out!=sizeof(NativeAdrenoAbiBoAllocReply))return false;
  const auto &r=*static_cast<const NativeAdrenoAbiBoImport *>(in);
  const uint64_t userEnd=UINT64_C(1)<<39;
  return r.address>=UINT64_C(0x100000000) && r.address<userEnd && r.bytes && r.bytes<=GtsScanoutMappingBytes143 && !((r.address|r.bytes)&4095) && r.bytes<=userEnd-r.address;
 }
 case NativeAdrenoMethodBoMap: {
  if(!in || size!=sizeof(NativeAdrenoAbiBoMap) || out!=sizeof(NativeAdrenoAbiBoMapReply))return false;
  const auto &r=*static_cast<const NativeAdrenoAbiBoMap *>(in);
  return r.handle && r.iova>=0x100000000ull && r.iova<0x100000000ull+GtsUserVaBytes125 && !(r.iova&4095) && (r.permissions==1 || r.permissions==3) && !r.writeback && r.shareability==2 && !r.reserved;
 }
 case NativeAdrenoMethodBoCpuMap:return in && size==sizeof(NativeAdrenoAbiBoCpuMap) && out==sizeof(NativeAdrenoAbiBoCpuMapReply);
 case NativeAdrenoMethodBoCpuUnmap:return in && size==sizeof(NativeAdrenoAbiBoCpuUnmap) && !out;
 case NativeAdrenoMethodBoFree:return in && size==sizeof(NativeAdrenoAbiBoFree) && !out;
 case NativeAdrenoMethodSetMetadata: {
  if(!in || size!=sizeof(NativeAdrenoAbiMetadata) || out)return false;
  const auto &r=*static_cast<const NativeAdrenoAbiMetadata *>(in);return r.bytes<=63 && !r.reserved;
 }
 case NativeAdrenoMethodSubmit: {
  if(!in || size!=sizeof(NativeAdrenoAbiSubmit) || out!=sizeof(NativeAdrenoAbiSubmitReply))return false;
  const auto &r=*static_cast<const NativeAdrenoAbiSubmit *>(in);
  if(issued>=GtsUserSubmissions121) {
   if(issued>=GtsUserSubmissions121+GtsRuntimeSubmissions127 || !r.buffer_count || r.buffer_count>NativeAdrenoAbiMaxBuffers || r.reserved || r.queue || r.wait_fence || r.wait_timeout_ns)return false;
   uint64_t total=0;
   for(unsigned i=0;i<NativeAdrenoAbiMaxBuffers;++i) {
    const auto &b=r.buffers[i];
    if(i>=r.buffer_count){if(b.handle || b.iova || b.bytes)return false;continue;}
    if(!b.handle || !b.bytes || (b.bytes&3) || (b.iova&3) || b.bytes>262144 || b.iova<0x100000000ull || b.iova>=0x101000000ull || b.bytes>0x101000000ull-b.iova)return false;
    total+=b.bytes;if(total>1048576)return false;
   }
   return true;
  }
  const uint64_t bytes[]={992,1068,1436};
  if(r.buffer_count!=1 || r.reserved || r.queue || r.wait_fence || r.wait_timeout_ns || !r.buffers[0].handle || r.buffers[0].iova!=0x100027000ull || r.buffers[0].bytes!=bytes[issued%3])return false;
  for(unsigned i=1;i<NativeAdrenoAbiMaxBuffers;++i)if(r.buffers[i].handle || r.buffers[i].iova || r.buffers[i].bytes)return false;
  return true;
 }
 case NativeAdrenoMethodWaitFence: {
  if(!in || size!=sizeof(NativeAdrenoAbiWaitFence) || out)return false;
  const auto &r=*static_cast<const NativeAdrenoAbiWaitFence *>(in);return r.fence>=24 && r.fence<=23+GtsUserSubmissions121+GtsRuntimeSubmissions127 && r.timeout_ns<=2000000000ull;
 }
 default:return false;
 }
}
static inline bool gtsUserRingWrite113(bool enabled,uint32_t reg,uint32_t v) {
 return enabled && ((reg==0x807 && v>=590 && v<=568+22*GtsUserSubmissions121 && (v-590)%22==0) || (reg==0x885 && v>=24 && v<=23+GtsUserSubmissions121));
}
