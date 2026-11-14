// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <IOKit/IOLib.h>
#include <IOKit/IOService.h>
#include <IOKit/IOUserClient.h>
#include <kern/task.h>
#include <console/serial_protos.h>
#include "ShengGmu.h"
#include "GtsGpuCp94.h"
#include "NativeAdrenoGpuContext.h"
#include "NativeAdrenoUserClient.h"
extern "C" NativeAdrenoGpuContext *gts_gpu_owner_context104(void);
extern "C" IOReturn native_adreno_publish(NativeAdrenoVm *,NativeAdrenoSubmit *,NativeAdrenoRing *,const NativeAdrenoRingClock *,const NativeAdrenoTimer *,const NativeAdrenoAbiDeviceInfo *,uint32_t,uint32_t);
extern "C" IOService *native_adreno_published_service(void);
extern "C" bool native_adreno_fences(uint32_t *,uint32_t *);
extern "C" volatile uint32_t native_adreno_cp_aperture[4];
extern "C" void gts_gpu_cp_quarantine94(ShengGmuDevice *);
extern "C" void gts_gpu_process_start105(ShengGmuDevice *,NativeAdrenoVm *,NativeAdrenoSubmit *,NativeAdrenoRing *,const GtsCpIo94 *);
extern "C" const NativeAdrenoTimer *gts_gpu_clock_prepare106(ShengGmuDevice *,const GtsCpIo94 *);
static NativeAdrenoRingClock gtsPublishClock104;
static const NativeAdrenoAbiDeviceInfo gtsPublishInfo104={0x43050a01u,3u<<20,0x1000000,0x1fffffffff000,UINT64_C(0x100000000),(UINT64_C(1)<<48)-UINT64_C(0x100000000),16,6,1,4,NativeAdrenoDeviceClientIova,0};
extern "C" void gts_gpu_runtime_bind200(ShengGmuDevice *);
static bool gtsPublishAttempted104;
// GOP handoff entry points are supplied by the linked board-qualified presenter142.
extern "C" int boot_log_export_put(uint32_t,uint32_t,uint32_t,const void *,uint32_t){return -1;}
extern "C" uint32_t native_adreno_publish_stats(uint32_t *);
extern "C" void gts_gpu_publish_start104(ShengGmuDevice *d,NativeAdrenoVm *vm,NativeAdrenoSubmit *driver,NativeAdrenoRing *ring,const GtsCpIo94 *io){
 gts_gpu_runtime_bind200(d);
 if(gtsPublishAttempted104)return;gtsPublishAttempted104=true;auto context=gts_gpu_owner_context104();
 if(!context || !io || !io->healthy || io->healthy(io->cookie) || context->vm()!=vm || context->inputBits()!=48 || !vm || vm->objectCount()!=11 || !driver || driver->outstanding() || !ring || ring->lastSubmitted()!=12 || ring->completedFence()!=12 || ring->outstanding()){
  kprintf("GTSPUBLISH104 refused=not-qualified\n");return;
 }
 const NativeAdrenoTimer *timer=gts_gpu_clock_prepare106(d,io);
 if(!timer){kprintf("GTSPUBLISH104 refused=GPU-clock-not-qualified\n");return;}
 gtsPublishClock104={io->cookie,io->now,io->idle};
 kprintf("GTSPUBLISH104 begin official=NativeAdrenoPublish owner=board-context87 cpu-table-switch=1 Metal=0 graphics=0\n");
 IOReturn status=native_adreno_publish(vm,driver,ring,&gtsPublishClock104,timer,&gtsPublishInfo104,48,36);
 auto service=native_adreno_published_service();uint32_t sent=0,done=0;bool fences=native_adreno_fences(&sent,&done);
 IOReturn opened=kIOReturnNotReady,queried=kIOReturnNotReady,closed=kIOReturnNotReady;NativeAdrenoAbiParams params={};IOUserClient *client=nullptr;
 NativeAdrenoAbiTimestamp timestamp[2]={};NativeAdrenoAbiDeviceInfo deviceInfo={};NativeAdrenoAbiStatus deviceStatus={};
 IOReturn clockStatus=kIOReturnNotReady,infoStatus=kIOReturnNotReady,statusStatus=kIOReturnNotReady;
 if(!status && service){
  opened=service->newUserClient(kernel_task,nullptr,0x4147,nullptr,&client);
  if(!opened && client){
   IOExternalMethodArguments args={};args.selector=NativeAdrenoMethodQuery;args.structureOutput=&params;args.structureOutputSize=sizeof(params);
   queried=client->externalMethod(NativeAdrenoMethodQuery,&args,nullptr,nullptr,nullptr);
   auto call=[&](uint32_t method,void *out,size_t bytes)->IOReturn {IOExternalMethodArguments a={};a.selector=method;a.structureOutput=out;a.structureOutputSize=bytes;return client->externalMethod(method,&a,nullptr,nullptr,nullptr);};
   infoStatus=call(NativeAdrenoMethodGetDeviceInfo,&deviceInfo,sizeof(deviceInfo));
   statusStatus=call(NativeAdrenoMethodGetStatus,&deviceStatus,sizeof(deviceStatus));
   clockStatus=call(NativeAdrenoMethodGetTimestamp,&timestamp[0],sizeof(timestamp[0]));
   if(!clockStatus){IOSleep(1);clockStatus=call(NativeAdrenoMethodGetTimestamp,&timestamp[1],sizeof(timestamp[1]));}
   closed=client->clientClose();client->release();
  }
 }
 uint32_t closedCount=0,openedCount=native_adreno_publish_stats(&closedCount);
 bool clockValid=!clockStatus && !infoStatus && !statusStatus && timestamp[0].ticks && timestamp[1].ticks>timestamp[0].ticks && !deviceStatus.faults && !deviceStatus.suspends && !memcmp(&deviceInfo,&gtsPublishInfo104,sizeof(deviceInfo));
 kprintf("GTSGPUCLOCK106 ABI-status=%x info-status=%x device-status=%x ticks=%llx/%llx faults=%llu suspends=%llu valid=%u\n",clockStatus,infoStatus,statusStatus,timestamp[0].ticks,timestamp[1].ticks,deviceStatus.faults,deviceStatus.suspends,clockValid);
 bool valid=clockValid && !status && service && fences && sent==12 && done==12 && native_adreno_cp_aperture[3]==1 && !opened && !queried && !closed && params.abi_version==2 && params.input_bits==48 && params.output_bits==36 && openedCount==1 && closedCount==1 && !driver->outstanding() && vm->objectCount()==11 && !io->healthy(io->cookie);
 kprintf("GTSPUBLISH104 status=%x registered=%u table-mode=%u fences=%u/%u client-open=%x query=%x close=%x ABI=%u bits=%u/%u clients=%u/%u healthy=%u userspace-enabled=0 Metal=0 graphics=0\n",valid?0:status?status:1,service!=nullptr,native_adreno_cp_aperture[3],sent,done,opened,queried,closed,params.abi_version,params.input_bits,params.output_bits,openedCount,closedCount,valid);

 if(!valid && d)gts_gpu_cp_quarantine94(d);
 else if(valid)gts_gpu_process_start105(d,vm,driver,ring,io);
}
