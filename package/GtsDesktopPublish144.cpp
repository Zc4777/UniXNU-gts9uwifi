// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <IOKit/IOService.h>
#include <IOKit/IOPlatformExpert.h>
#include <IOKit/IOLib.h>
#include <libkern/c++/OSMetaClass.h>
#include <libkern/c++/OSSymbol.h>
#include <mach/kmod.h>
#include <console/serial_protos.h>
extern "C" kmod_info_t g_kernel_kmod_info;
extern "C" kern_return_t OSKextLoadKextWithIdentifier(const char *);
extern "C" void gts_accelerator_static_init144(void);
extern "C" IOService *native_adreno_accelerator_allocate(void);
extern "C" unsigned native_adreno_accelerator_instance_size(void);
extern "C" void gts_gpu_dcvs_start164(void);
static IOService *gtsDesktopAccelerator144;
static volatile uint32_t gtsDesktopReady145;
extern "C" void gts_desktop_publish144(void) {
 if(gtsDesktopAccelerator144)return;
 kern_return_t loaded=OSKextLoadKextWithIdentifier("com.apple.iokit.IOGPUFamily");
 const OSSymbol *name=OSSymbol::withCString("IOAcceleratorES");const OSMetaClass *parent=name?OSMetaClass::getMetaClassWithName(name):nullptr;OSSafeReleaseNULL(name);
 if(loaded||!parent||parent->getClassSize()!=136){kprintf("GTSDESKTOP144 publish-refused stage=base status=%x parent=%u\n",loaded,parent!=nullptr);return;}
 void *handle=OSMetaClass::preModLoad(g_kernel_kmod_info.name);if(!handle){kprintf("GTSDESKTOP144 publish-refused stage=preModLoad\n");return;}
 gts_accelerator_static_init144();kern_return_t meta=OSMetaClass::postModLoad(handle);
 if(meta||native_adreno_accelerator_instance_size()!=136){kprintf("GTSDESKTOP144 publish-refused stage=metadata status=%x\n",meta);return;}
 IOService *service=native_adreno_accelerator_allocate();bool initialized=service&&service->init(),attached=false;
 if(initialized&&service->setProperty("MetalPluginName","NativeAdrenoMetal")&&service->setProperty("MetalPluginClassName","NativeAdrenoMetalDevice")&&service->setProperty("NativeSandboxGrantProcess","backboardd,Preferences,iconservicesagent"))attached=service->attach(IOService::getPlatform());
 if(!attached){if(service)service->release();kprintf("GTSDESKTOP144 publish-refused stage=attach init=%u\n",initialized);return;}
 gtsDesktopAccelerator144=service;service->registerService();
 gts_gpu_dcvs_start164();
 __atomic_store_n(&gtsDesktopReady145,1,__ATOMIC_RELEASE);kprintf("GTSDESKTOP144 published IOAcceleratorES=1 plugin=NativeAdrenoMetal client=backboardd tests=disabled\n");
}

#include <pexpert/pexpert.h>
#include "GtsDesktopStartup145.h"
extern "C" bool gts_gpu_user_enabled113(void);
extern "C" bool gts_gpu_worker_finished145(void);
extern "C" void gts_desktop_wait_before_launchd145(void) {
 unsigned stage=0;PE_parse_boot_argn("gts-gpu-stage",&stage,sizeof stage);if(stage!=3){kprintf("GTSSTART145 boot-gate skipped stage=%u\n",stage);return;}
 kprintf("GTSSTART145 boot-gate begin before-launchd=1 limit-ms=60000\n");unsigned polls=0;
 unsigned outcome=gtsStartupWait145([]{return __atomic_load_n(&gtsDesktopReady145,__ATOMIC_ACQUIRE)&&gts_gpu_user_enabled113();},[]{return gts_gpu_worker_finished145();},[]{IOSleep(100);},&polls);
 kprintf("GTSSTART145 boot-gate outcome=%u ready=%u waited-ms=%u launchd-continue=1\n",outcome,unsigned(outcome==1),polls*100);
}
