#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#include <IOKit/IOKitLib.h>
#include <objc/message.h>
#include <objc/runtime.h>
#include <dlfcn.h>
#include <unistd.h>
#include "GtsPluginTrace147.h"
static void report150(const char *phase,long value,const char *detail){char line[224];snprintf(line,sizeof line,"Loader151 %s=%ld %.175s",phase,value,detail?:"<none>");gtsPluginTrace147(line);}
static void discovery150(){
 void *io=dlopen("/System/Library/Frameworks/IOKit.framework/IOKit",RTLD_NOW|RTLD_LOCAL);if(!io){report150("discovery-IOKit",0,dlerror());return;}
 auto matching=reinterpret_cast<decltype(&IOServiceMatching)>(dlsym(io,"IOServiceMatching"));auto services=reinterpret_cast<decltype(&IOServiceGetMatchingServices)>(dlsym(io,"IOServiceGetMatchingServices"));auto next=reinterpret_cast<decltype(&IOIteratorNext)>(dlsym(io,"IOIteratorNext"));auto property=reinterpret_cast<decltype(&IORegistryEntryCreateCFProperty)>(dlsym(io,"IORegistryEntryCreateCFProperty"));auto release=reinterpret_cast<decltype(&IOObjectRelease)>(dlsym(io,"IOObjectRelease"));
 if(!matching||!services||!next||!property||!release){report150("discovery-exports",0,nullptr);return;}
 io_iterator_t iterator=0;int status=services(MACH_PORT_NULL,matching("IOAcceleratorES"),&iterator);report150("matching-status",status,nullptr);if(status)return;
 unsigned count=0,native=0;io_service_t service=0;
 while(count<8&&(service=next(iterator))){++count;CFTypeRef name=property(service,CFSTR("MetalPluginName"),kCFAllocatorDefault,0);CFTypeRef cls=property(service,CFSTR("MetalPluginClassName"),kCFAllocatorDefault,0);NSString *n=name&&CFGetTypeID(name)==CFStringGetTypeID()?(__bridge NSString*)name:nil;NSString *c=cls&&CFGetTypeID(cls)==CFStringGetTypeID()?(__bridge NSString*)cls:nil;char detail[180];snprintf(detail,sizeof detail,"name=%s class=%s",n.UTF8String?:"<missing>",c.UTF8String?:"<missing>");report150("service",count,detail);if([n isEqualToString:@"NativeAdrenoMetal"])++native;if(name)CFRelease(name);if(cls)CFRelease(cls);release(service);}
 release(iterator);
 // Only our known service may be exercised. Its init rejects this monitor
 // before native_bridge_metal_open; no GPU VM, queue or work is created.
 if(count==1&&native==1){gtsPluginTrace147("Loader151 original-Metal-discovery begin expected-monitor-refusal=1");id<MTLDevice> device=MTLCreateSystemDefaultDevice();report150("original-default-device",device!=nil,device?device.name.UTF8String:"nil (monitor policy)");}
 else report150("original-discovery-skipped",count,"requires exactly one native service");
}
static void bundle150(){
 NSBundle *bundle=[NSBundle bundleWithPath:@"/System/Library/Extensions/NativeAdrenoMetal.bundle"];NSError *error=nil;BOOL preflight=bundle&&[bundle preflightAndReturnError:&error];report150("bundle-preflight",preflight,error.description.UTF8String);error=nil;BOOL loaded=bundle&&[bundle loadAndReturnError:&error];report150("bundle-loaded",loaded,error.description.UTF8String);Class principal=loaded?bundle.principalClass:Nil;report150("principal",principal!=Nil,principal?class_getName(principal):nullptr);
}
int main(){@autoreleasepool {
 sleep(3);gtsPluginTrace147("Loader151 begin canonical-discovery-before-manual-load no-native-GPU-work=1");
 @try{discovery150();bundle150();} @catch(NSException *exception){report150("loader-exception",0,exception.description.UTF8String);}
 gtsPluginTrace147("Loader151 system-oslog unavailable-in-target-scope0 use-GTSIO151-and-GTSLOAD151=1");
 }return 0;}
