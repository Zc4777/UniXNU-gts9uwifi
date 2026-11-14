#pragma once
#include <IOKit/IOKitLib.h>
#include <dlfcn.h>
#include <pthread.h>
#include <mach/mach.h>
// Resolve independently of plugin initialization. Never creates a GPU client.
static void gtsPluginTrace147(const char *text) {
 static pthread_mutex_t lock=PTHREAD_MUTEX_INITIALIZER;
 void *library=dlopen("/System/Library/Frameworks/IOKit.framework/IOKit",RTLD_NOW|RTLD_LOCAL);if(!library)return;
 auto match=reinterpret_cast<decltype(&IOServiceMatching)>(dlsym(library,"IOServiceMatching"));auto lookup=reinterpret_cast<decltype(&IOServiceGetMatchingService)>(dlsym(library,"IOServiceGetMatchingService"));auto open=reinterpret_cast<decltype(&IOServiceOpen)>(dlsym(library,"IOServiceOpen"));auto release=reinterpret_cast<decltype(&IOObjectRelease)>(dlsym(library,"IOObjectRelease"));
 if(!match||!lookup||!open||!release)return;io_service_t service=lookup(MACH_PORT_NULL,match("IOAcceleratorES"));if(!service)return;
 pthread_mutex_lock(&lock);io_connect_t unused=0;open(service,mach_task_self(),0x41477ff0,&unused);
 for(unsigned i=0;text&&text[i]&&i<220;++i){unsigned char c=text[i];open(service,mach_task_self(),0x41477000u+(c>=32&&c<=126?c:'?'),&unused);}
 open(service,mach_task_self(),0x41477ff1,&unused);pthread_mutex_unlock(&lock);release(service);
}
