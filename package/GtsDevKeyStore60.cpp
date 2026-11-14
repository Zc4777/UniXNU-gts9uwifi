// SPDX-License-Identifier: BSD-2-Clause-Patent
// Explicitly authorized unprotected development fixture. Provides no keys or data protection.
#include <IOKit/IOService.h>
#include <IOKit/IOLib.h>
#include <libkern/c++/OSMetaClass.h>
#include <libkern/c++/OSSymbol.h>
#include <pexpert/pexpert.h>
#include <mach/kmod.h>
#include <IOKit/IOWorkLoop.h>
#include <IOKit/IOTimerEventSource.h>
#include <sys/proc.h>
extern "C" kmod_info_t g_kernel_kmod_info;
extern "C" void gts_dev_keystore_static_init60(void);
extern "C" IOService *native_keyevents_allocate(void);
static volatile uint32_t opened60,calls60;
extern "C" bool native_aks_state_enabled(void){unsigned enabled=1;PE_parse_boot_argn("gts-dev-keystore",&enabled,sizeof(enabled));return enabled==1;}
extern "C" uint32_t native_aks_lock_state(void){return 3;} // no passcode, as the explicitly unprotected fixture actually operates
extern "C" void native_keyevents_open_refused(void){kprintf("GTSDEVKS60 open-refused=1\n");}
extern "C" void native_aks_opened(void){unsigned n=__sync_add_and_fetch(&opened60,1);if(n<=16)kprintf("GTSDEVKS60 opened=%u no-key-protection=1\n",n);}
// Observation only: no request buffers, keys, identities or credentials are copied.
static volatile uint32_t bySelector61[128],failedSelector61[128];
static IOWorkLoop *diagLoop61;
static IOTimerEventSource *diagTimer61;
static unsigned diagSamples61;
extern "C" void native_aks_call(uint32_t selector,int32_t result){
 unsigned n=__sync_add_and_fetch(&calls60,1);
 unsigned slot=selector<127?selector:127;
 unsigned seen=__sync_add_and_fetch(&bySelector61[slot],1);
 if(result)__sync_add_and_fetch(&failedSelector61[slot],1);
 // Keep failures visible over time, but bound serial load.
 if(n<=64 || (result && (seen<=8 || !(seen&255)))) {
  char name[64]={};proc_selfname(name,sizeof(name));
  kprintf("GTSDEVKS61 call=%u pid=%d process=%s selector=%u seen=%u result=%x\n",n,proc_selfpid(),name,selector,seen,result);
 }
}
static bool watched61(const char *name){
 const char *names[]={"SpringBoard","backboardd","securityd","keybagd","usermanagerd","mobileactivation","dataaccessd","installd","launchd","Setup","PreBoard","UserEventAgent","migrat","mobile_obliterator"};
 for(unsigned i=0;i<sizeof(names)/sizeof(names[0]);++i)if(!strncmp(name,names[i],strlen(names[i])))return true;
 return false;
}
static void diagTick61(OSObject *,IOTimerEventSource *timer){
 unsigned sample=++diagSamples61;
 kprintf("GTSPROGRESS61 sample=%u seconds=%u calls=%u wrap10=%u/%u stash34=%u/%u info93=%u/%u state17=%u/%u\n",sample,sample*30,calls60,bySelector61[10],failedSelector61[10],bySelector61[34],failedSelector61[34],bySelector61[93],failedSelector61[93],bySelector61[17],failedSelector61[17]);
 unsigned present=0,watched=0;
 // Public proc_name copies a bounded name. Scan is explicitly capped; no private proc/task layout or allproc lock.
 for(int pid=1;pid<=2048;++pid){char name[64]={};proc_name(pid,name,sizeof(name));if(!name[0])continue;++present;
  if(watched61(name)){++watched;kprintf("GTSPROGRESS61 process sample=%u pid=%d name=%s\n",sample,pid,name);}}
 kprintf("GTSPROGRESS61 census sample=%u pid-limit=2048 present=%u watched=%u\n",sample,present,watched);
 if(sample<60)timer->setTimeoutMS(30000);
}
static void diagStart61(IOService *service){
 diagLoop61=IOWorkLoop::workLoop();if(!diagLoop61){kprintf("GTSPROGRESS61 workloop=0\n");return;}
 diagTimer61=IOTimerEventSource::timerEventSource(service,diagTick61);
 if(!diagTimer61 || diagLoop61->addEventSource(diagTimer61)!=kIOReturnSuccess){OSSafeReleaseNULL(diagTimer61);OSSafeReleaseNULL(diagLoop61);kprintf("GTSPROGRESS61 timer=0\n");return;}
 diagTimer61->setTimeoutMS(30000);kprintf("GTSPROGRESS61 enabled=1 period=30 samples=60 dedicated-workloop=1\n");
}

extern "C" void gts_ui_wait_start63(void);
extern "C" void gts_dev_keystore_start60(void){
 if(!native_aks_state_enabled()){kprintf("GTSDEVKS60 disabled=1\n");return;}
 static bool attempted;if(attempted)return;attempted=true;
 const OSSymbol *name=OSSymbol::withCString("AppleKeyStore");const OSMetaClass *existing=name?OSMetaClass::getMetaClassWithName(name):nullptr;OSSafeReleaseNULL(name);
 if(existing){kprintf("GTSDEVKS60 existing-class=1 refused=1\n");return;}
 void *handle=OSMetaClass::preModLoad(g_kernel_kmod_info.name);if(!handle){kprintf("GTSDEVKS60 meta-handle=0\n");return;}
 gts_dev_keystore_static_init60();int meta=OSMetaClass::postModLoad(handle);kprintf("GTSDEVKS60 meta=%d\n",meta);if(meta)return;
 IOService *parent=IOService::getResourceService(),*service=native_keyevents_allocate();bool attached=false,started=false;
 if(parent&&service&&service->init()&&(attached=service->attach(parent)))started=service->start(parent);
 if(!started){if(attached)service->detach(parent);OSSafeReleaseNULL(service);kprintf("GTSDEVKS60 start-failed=1\n");return;}
 service->setProperty("DevelopmentNoKeyProtection",true);
 diagStart61(service);
 gts_ui_wait_start63();
 kprintf("GTSDEVKS60 active=1 no-passcode=1 key-operations=0 storage-protection=0\n");
}
