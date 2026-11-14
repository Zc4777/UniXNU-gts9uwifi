#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#include <IOKit/IOKitLib.h>
#import <IOSurface/IOSurfaceRef.h>
#import <objc/runtime.h>
#include <dispatch/dispatch.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#include <dlfcn.h>
#include <atomic>
#include "GtsMetalDiagnostics138.h"
#include "GtsMetalProbe141.h"
#include "NativeBridgeMetalFrontend.h"
static void (*gNote141)(const char *);
static NSMutableArray *gRetained141;
static std::atomic<unsigned> gMissing141,gRealEvents141;
static const char *gStage141="entry";
static void note141(const char *format,...) {
 char text[224];va_list args;va_start(args,format);vsnprintf(text,sizeof text,format,args);va_end(args);if(gNote141)gNote141(text);
}
// Runs under the frontend's problem lock: never call its status/query APIs
// from this hook. Only publish the real text to the board's existing log path.
static void problem141(const char *text){++gRealEvents141;note141("FAIL Metal141 real-problem=%s",text?text:"<null>");}
static void diagnostics141(const char *stage){
 char text[200]={};uint64_t total=native_bridge_metal_first_problem(text,sizeof text);text[sizeof text-1]=0;
 note141("Metal141 diagnostics stage=%s total=%llu real-events=%u missing=%u actionable=%u",stage,(unsigned long long)total,gRealEvents141.load(),gMissing141.load(),unsigned(text[0]!=0));
 if(text[0])note141("Metal141 real-text=%s",text);
}
static void missing141(const char *cls,const char *selector){++gMissing141;note141("FAIL Metal141 missing class=%s selector=%s",cls,selector);}
static bool surfaceService141() {
 void *library=dlopen("/System/Library/Frameworks/IOKit.framework/IOKit",RTLD_NOW|RTLD_LOCAL);
 auto match=library?reinterpret_cast<decltype(&IOServiceMatching)>(dlsym(library,"IOServiceMatching")):nullptr;
 auto lookup=library?reinterpret_cast<decltype(&IOServiceGetMatchingService)>(dlsym(library,"IOServiceGetMatchingService")):nullptr;
 auto open=library?reinterpret_cast<decltype(&IOServiceOpen)>(dlsym(library,"IOServiceOpen")):nullptr;
 auto close=library?reinterpret_cast<decltype(&IOServiceClose)>(dlsym(library,"IOServiceClose")):nullptr;
 auto release=library?reinterpret_cast<decltype(&IOObjectRelease)>(dlsym(library,"IOObjectRelease")):nullptr;
 if(!match||!lookup||!open||!close||!release){note141("FAIL IOSurface141 service-exports");return false;}
 io_service_t service=lookup(MACH_PORT_NULL,match("IOSurfaceRoot"));
 if(!service){note141("FAIL IOSurface141 service-not-found class=IOSurfaceRoot");return false;}
 io_connect_t connection=0;kern_return_t status=open(service,mach_task_self(),0,&connection);
 release(service);
 note141("IOSurface141 service-open status=%x connection=%u expected-client=IOSurfaceRootUserClient",unsigned(status),unsigned(connection!=0));
 if(status||!connection){if(connection)close(connection);return false;}
 kern_return_t closed=close(connection);note141("IOSurface141 service-close status=%x",unsigned(closed));
 return !closed;
}

static void presentInfo141() {
 void *library=dlopen("/System/Library/Frameworks/IOKit.framework/IOKit",RTLD_NOW|RTLD_LOCAL);
 auto match=library?reinterpret_cast<decltype(&IOServiceMatching)>(dlsym(library,"IOServiceMatching")):nullptr;
 auto lookup=library?reinterpret_cast<decltype(&IOServiceGetMatchingService)>(dlsym(library,"IOServiceGetMatchingService")):nullptr;
 auto release=library?reinterpret_cast<decltype(&IOObjectRelease)>(dlsym(library,"IOObjectRelease")):nullptr;
 auto property=library?reinterpret_cast<decltype(&IORegistryEntryCreateCFProperty)>(dlsym(library,"IORegistryEntryCreateCFProperty")):nullptr;
 if(!match||!lookup||!release||!property){note141("Present141 readiness-query unavailable");return;}
 io_service_t presenter=lookup(MACH_PORT_NULL,match("NativeGOPPresenter"));bool registered=presenter!=0;if(presenter)release(presenter);
 io_service_t accelerator=lookup(MACH_PORT_NULL,match("NativeAdrenoGpuPublished"));char plugin[96]={};
 if(accelerator){CFTypeRef value=property(accelerator,CFSTR("MetalPluginName"),kCFAllocatorDefault,0);release(accelerator);
  if(value){if(CFGetTypeID(value)==CFStringGetTypeID())(void)CFStringGetCString((CFStringRef)value,plugin,sizeof plugin,kCFStringEncodingUTF8);CFRelease(value);}}
 note141("Present141 readiness presenter-service=%u accelerator=%u plugin=%s test-scanout-writes=0",unsigned(registered),unsigned(accelerator!=0),plugin[0]?plugin:"<none>");
}

struct GtsCompositeResult141 {bool passed,retained;unsigned pixels,padding;uint64_t status;};
static IOSurfaceRef gCompositeRetained141,gCompositeSourceRetained141;
static GtsCompositeResult141 composite141(id<MTLDevice> device,id<MTLLibrary> library,id<MTLTexture> layer,IOSurfaceRef source,id<MTLBuffer> colours,id<MTLCommandQueue> queue) {
 GtsCompositeResult141 result={};gStage141="composition-prepare";
 size_t sourceBytes=IOSurfaceGetAllocSize(source);uint8_t sourceBefore[65536];
 if(!sourceBytes||sourceBytes>sizeof sourceBefore||IOSurfaceLock(source,kIOSurfaceLockReadOnly,nullptr)){note141("FAIL Composite141 source-snapshot-lock");return result;}
 void *sourceBase=IOSurfaceGetBaseAddress(source);if(sourceBase)memcpy(sourceBefore,sourceBase,sourceBytes);
 kern_return_t sourceUnlock=IOSurfaceUnlock(source,kIOSurfaceLockReadOnly,nullptr);if(!sourceBase||sourceUnlock){note141("FAIL Composite141 source-snapshot-unlock");return result;}
 IOSurfaceRef destination=IOSurfaceCreate((__bridge CFDictionaryRef)@{(id)kIOSurfaceWidth:@64,(id)kIOSurfaceHeight:@64,(id)kIOSurfaceBytesPerElement:@4,(id)kIOSurfaceBytesPerRow:@384,(id)kIOSurfacePixelFormat:@((uint32_t)0x52474241)});
 if(!destination){note141("FAIL Composite141 destination-create");return result;}
 struct Owner {IOSurfaceRef value;~Owner(){if(value)CFRelease(value);}} owner{destination};
 size_t row=IOSurfaceGetBytesPerRow(destination),allocation=IOSurfaceGetAllocSize(destination);void *base=IOSurfaceGetBaseAddress(destination);
 note141("Composite141 layout row=%lu allocation=%lu source-bytes=%lu",(unsigned long)row,(unsigned long)allocation,(unsigned long)sourceBytes);
 if(!base||((uintptr_t)base&4095)||row!=384||allocation<row*64||allocation>65536||(allocation&4095)||IOSurfaceGetWidth(destination)!=64||IOSurfaceGetHeight(destination)!=64||IOSurfaceGetPixelFormat(destination)!=0x52474241){note141("FAIL Composite141 layout");return result;}
 if(IOSurfaceLock(destination,0,nullptr)){note141("FAIL Composite141 destination-init-lock");return result;}memset(base,0xa5,allocation);
 if(IOSurfaceUnlock(destination,0,nullptr)){note141("FAIL Composite141 destination-init-unlock");return result;}
 auto descriptor=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA8Unorm width:64 height:64 mipmapped:NO];descriptor.storageMode=MTLStorageModeShared;descriptor.usage=MTLTextureUsageRenderTarget|MTLTextureUsageShaderRead;
 id<MTLTexture> target=[device newTextureWithDescriptor:descriptor iosurface:destination plane:0];
 if(!target||target.iosurface!=destination){note141("FAIL Composite141 destination-import");return result;}
 MTLRenderPipelineDescriptor *pd=[MTLRenderPipelineDescriptor new];pd.vertexFunction=[library newFunctionWithName:@"colored_vertex"];pd.fragmentFunction=[library newFunctionWithName:@"sampled_fragment"];pd.colorAttachments[0].pixelFormat=MTLPixelFormatRGBA8Unorm;
 NSError *error=nil;note141("Composite141 sampled-pipeline begin");id<MTLRenderPipelineState> pipeline=[device newRenderPipelineStateWithDescriptor:pd error:&error];
 if(!pipeline||error){note141("FAIL Composite141 sampled-pipeline %s",error.localizedDescription.UTF8String?:"nil");return result;}
 id<MTLCommandBuffer> command=[queue commandBuffer];if(!command){note141("FAIL Composite141 command");return result;}
 auto pass=[MTLRenderPassDescriptor renderPassDescriptor];pass.colorAttachments[0].texture=target;pass.colorAttachments[0].loadAction=MTLLoadActionClear;pass.colorAttachments[0].storeAction=MTLStoreActionStore;pass.colorAttachments[0].clearColor=MTLClearColorMake(0,1,0,1);
 id<MTLRenderCommandEncoder> encoder=[command renderCommandEncoderWithDescriptor:pass];if(!encoder){note141("FAIL Composite141 encoder");return result;}
 const float positions[12]={-1,-1,1,-1,1,1,-1,-1,1,1,-1,1};
 [encoder setRenderPipelineState:pipeline];[encoder setVertexBytes:positions length:sizeof positions atIndex:0];[encoder setVertexBuffer:colours offset:64 atIndex:1];[encoder setFragmentTexture:layer atIndex:0];
 // The original AIR samples normalized position.xy/8; this viewport reads the
 // whole64x64 source into the top-left8x8 corner, leaving green clear outside.
 [encoder setViewport:(MTLViewport){0,0,8,8,0,1}];[encoder setScissorRect:(MTLScissorRect){0,0,64,64}];[encoder setCullMode:MTLCullModeNone];[encoder drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:6];[encoder endEncoding];
 dispatch_semaphore_t done=dispatch_semaphore_create(0);if(!done){note141("FAIL Composite141 semaphore");return result;}
 [command addCompletedHandler:^(id<MTLCommandBuffer>){dispatch_semaphore_signal(done);}];
 gRetained141=[NSMutableArray arrayWithObjects:device,library,layer,colours,target,pipeline,queue,command,encoder,nil];gCompositeRetained141=(IOSurfaceRef)CFRetain(destination);gCompositeSourceRetained141=(IOSurfaceRef)CFRetain(source);gStage141="composition-submit";
 note141("Composite141 commit begin sample=64x64-to-8x8 destination=64x64 clear=green timeout-ms=10000");[command commit];
 long waited=dispatch_semaphore_wait(done,dispatch_time(DISPATCH_TIME_NOW,10000ull*NSEC_PER_MSEC));result.status=command.status;note141("Composite141 completion wait=%ld status=%llu",waited,(unsigned long long)result.status);
 if(waited){result.retained=true;note141("FAIL Composite141 timeout both-surfaces-retained=1");return result;}
 gRetained141=nil;CFRelease(gCompositeRetained141);gCompositeRetained141=nullptr;CFRelease(gCompositeSourceRetained141);gCompositeSourceRetained141=nullptr;
 if(result.status!=MTLCommandBufferStatusCompleted||command.error){note141("FAIL Composite141 command %s",command.error.localizedDescription.UTF8String?:"incomplete");return result;}
 gStage141="composition-verify";
 if(IOSurfaceLock(destination,kIOSurfaceLockReadOnly,nullptr)){note141("FAIL Composite141 destination-read-lock");return result;}
 struct Unlock {IOSurfaceRef value;~Unlock(){if(value)(void)IOSurfaceUnlock(value,kIOSurfaceLockReadOnly,nullptr);}} unlock{destination};
 auto out=static_cast<const volatile uint8_t *>(IOSurfaceGetBaseAddress(destination));if(!out||IOSurfaceGetBytesPerRow(destination)!=row||IOSurfaceGetAllocSize(destination)!=allocation){note141("FAIL Composite141 completed-layout");return result;}
 for(unsigned y=0;y<64;++y)for(unsigned x=0;x<64;++x){bool sampled=x<8&&y<8,red=sampled&&x>=2&&x<6&&y>=2&&y<6;size_t at=row*y+4*x;
  if(out[at]!=(red?255:0)||out[at+1]!=(sampled?0:255)||out[at+2]!=((sampled&&!red)?255:0)||out[at+3]!=255){note141("FAIL Composite141 pixel=%u,%u actual=%u,%u,%u,%u",x,y,unsigned(out[at]),unsigned(out[at+1]),unsigned(out[at+2]),unsigned(out[at+3]));return result;}++result.pixels;}
 for(size_t at=0;at<allocation;++at)if(at>=row*64||at%row>=256){if(out[at]!=0xa5){note141("FAIL Composite141 padding-offset=%lu",(unsigned long)at);return result;}++result.padding;}
 if(IOSurfaceUnlock(destination,kIOSurfaceLockReadOnly,nullptr)){unlock.value=nullptr;note141("FAIL Composite141 destination-read-unlock");return result;}unlock.value=nullptr;
 if(IOSurfaceLock(source,kIOSurfaceLockReadOnly,nullptr)){note141("FAIL Composite141 source-read-lock");return result;}Unlock sourceLock{source};
 auto actual=static_cast<const volatile uint8_t *>(IOSurfaceGetBaseAddress(source));if(!actual||IOSurfaceGetAllocSize(source)!=sourceBytes){note141("FAIL Composite141 source-layout");return result;}
 for(size_t at=0;at<sourceBytes;++at)if(actual[at]!=sourceBefore[at]){note141("FAIL Composite141 source-modified offset=%lu",(unsigned long)at);return result;}
 if(IOSurfaceUnlock(source,kIOSurfaceLockReadOnly,nullptr)){sourceLock.value=nullptr;note141("FAIL Composite141 source-read-unlock");return result;}sourceLock.value=nullptr;
 result.passed=true;note141("Composite141 PASS pixels=%u sampled=64 red=16 blue=48 green=4032 padding=%u source-bytes=%lu source-unchanged=1",result.pixels,result.padding,(unsigned long)sourceBytes);return result;
}

struct GtsSurfaceResult141 {bool passed,retained;unsigned pixels,padding;uint64_t status;};
static IOSurfaceRef gSurfaceRetained141;
static GtsSurfaceResult141 surface141(id<MTLDevice> device,id<MTLLibrary> library,id<MTLRenderPipelineState> pipeline,id<MTLBuffer> vertices,id<MTLBuffer> colours,id<MTLCommandQueue> queue) {
 GtsSurfaceResult141 result={};gStage141="IOSurface-service-open";
 if(!surfaceService141())return result;
 gStage141="IOSurface-create";
 note141("IOSurface141 create begin width=64 height=64 row=320 bytes-per-element=4 format=RGBA explicit-service-grant=1");
 IOSurfaceRef surface=IOSurfaceCreate((__bridge CFDictionaryRef)@{
  (id)kIOSurfaceWidth:@64,(id)kIOSurfaceHeight:@64,(id)kIOSurfaceBytesPerElement:@4,
  (id)kIOSurfaceBytesPerRow:@320,(id)kIOSurfacePixelFormat:@((uint32_t)0x52474241)});
 if(!surface){note141("FAIL IOSurface141 create");return result;}
 struct Owner {IOSurfaceRef value;~Owner(){if(value)CFRelease(value);}} owner{surface};
 size_t row=IOSurfaceGetBytesPerRow(surface),allocation=IOSurfaceGetAllocSize(surface);void *base=IOSurfaceGetBaseAddress(surface);
 note141("IOSurface141 layout width=%lu height=%lu row=%lu alloc=%lu page-aligned=%u",(unsigned long)IOSurfaceGetWidth(surface),(unsigned long)IOSurfaceGetHeight(surface),(unsigned long)row,(unsigned long)allocation,unsigned(base&&!((uintptr_t)base&4095)));
 if(IOSurfaceGetWidth(surface)!=64||IOSurfaceGetHeight(surface)!=64||IOSurfaceGetBytesPerElement(surface)!=4||IOSurfaceGetPixelFormat(surface)!=0x52474241||row!=320||allocation<row*64||allocation>65536||(allocation&4095)||!base||((uintptr_t)base&4095)){note141("FAIL IOSurface141 layout");return result;}
 if(IOSurfaceLock(surface,0,nullptr)){note141("FAIL IOSurface141 initial-lock");return result;}
 memset(base,0xa5,allocation);
 if(IOSurfaceUnlock(surface,0,nullptr)){note141("FAIL IOSurface141 initial-unlock");return result;}
 gStage141="IOSurface-import";
 auto descriptor=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA8Unorm width:64 height:64 mipmapped:NO];descriptor.storageMode=MTLStorageModeShared;descriptor.usage=MTLTextureUsageRenderTarget|MTLTextureUsageShaderRead;
 id<MTLTexture> texture=[device newTextureWithDescriptor:descriptor iosurface:surface plane:0];
 if(!texture||texture.iosurface!=surface||texture.width!=64||texture.height!=64||texture.pixelFormat!=MTLPixelFormatRGBA8Unorm){note141("FAIL IOSurface141 import-texture");return result;}
 note141("IOSurface141 import-texture ok real-surface=1 shared=1");
 id<MTLCommandBuffer> command=[queue commandBuffer];if(!command){note141("FAIL IOSurface141 command");return result;}
 auto pass=[MTLRenderPassDescriptor renderPassDescriptor];pass.colorAttachments[0].texture=texture;pass.colorAttachments[0].loadAction=MTLLoadActionClear;pass.colorAttachments[0].storeAction=MTLStoreActionStore;pass.colorAttachments[0].clearColor=MTLClearColorMake(0,0,1,1);
 id<MTLRenderCommandEncoder> encoder=[command renderCommandEncoderWithDescriptor:pass];if(!encoder){note141("FAIL IOSurface141 encoder");return result;}
 [encoder setRenderPipelineState:pipeline];[encoder setVertexBuffer:vertices offset:64 atIndex:0];[encoder setVertexBuffer:colours offset:64 atIndex:1];
 [encoder setViewport:(MTLViewport){0,0,64,64,0,1}];[encoder setScissorRect:(MTLScissorRect){0,0,64,64}];[encoder setCullMode:MTLCullModeNone];[encoder setTriangleFillMode:MTLTriangleFillModeFill];
 [encoder drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:6];[encoder endEncoding];
 dispatch_semaphore_t done=dispatch_semaphore_create(0);if(!done){note141("FAIL IOSurface141 semaphore");return result;}
 [command addCompletedHandler:^(id<MTLCommandBuffer>){dispatch_semaphore_signal(done);}];
 // The frontend's imported buffer owns a surface reference too. Keep an
 // explicit one until the completion handler is delivered, including timeout.
 gRetained141=[NSMutableArray arrayWithObjects:device,pipeline,vertices,colours,texture,queue,command,encoder,nil];
 gSurfaceRetained141=(IOSurfaceRef)CFRetain(surface);gStage141="IOSurface-commit-completion";
 note141("IOSurface141 commit begin timeout-ms=10000 direct-target=1");[command commit];
 long waited=dispatch_semaphore_wait(done,dispatch_time(DISPATCH_TIME_NOW,10000ull*NSEC_PER_MSEC));result.status=command.status;
 note141("IOSurface141 completion wait=%ld status=%llu",waited,(unsigned long long)result.status);
 if(waited){result.retained=true;note141("FAIL IOSurface141 timeout all-owners-retained=1");return result;}
 gRetained141=nil;CFRelease(gSurfaceRetained141);gSurfaceRetained141=nullptr;
 if(result.status!=MTLCommandBufferStatusCompleted||command.error){note141("FAIL IOSurface141 command-error %s",command.error.localizedDescription.UTF8String?:"incomplete");return result;}
 gStage141="IOSurface-CPU-verification";
 if(IOSurfaceLock(surface,kIOSurfaceLockReadOnly,nullptr)){note141("FAIL IOSurface141 read-lock");return result;}
 struct Unlock {IOSurfaceRef value;~Unlock(){if(value)(void)IOSurfaceUnlock(value,kIOSurfaceLockReadOnly,nullptr);}} unlock{surface};
 auto out=static_cast<const volatile uint8_t *>(IOSurfaceGetBaseAddress(surface));
 if(!out||IOSurfaceGetBytesPerRow(surface)!=row||IOSurfaceGetAllocSize(surface)!=allocation){note141("FAIL IOSurface141 completed-layout");return result;}
 for(unsigned y=0;y<64;++y)for(unsigned x=0;x<64;++x){bool red=x>=16&&x<48&&y>=16&&y<48;size_t at=row*y+4*x;
  if(out[at]!=(red?255:0)||out[at+1]!=0||out[at+2]!=(red?0:255)||out[at+3]!=255){note141("FAIL IOSurface141 pixel=%u,%u actual=%u,%u,%u,%u",x,y,unsigned(out[at]),unsigned(out[at+1]),unsigned(out[at+2]),unsigned(out[at+3]));return result;}++result.pixels;}
 for(size_t at=0;at<allocation;++at)if(at>=row*64||at%row>=256){if(out[at]!=0xa5){note141("FAIL IOSurface141 padding-offset=%lu actual=%u",(unsigned long)at,unsigned(out[at]));return result;}++result.padding;}
 if(IOSurfaceUnlock(surface,kIOSurfaceLockReadOnly,nullptr)){unlock.value=nullptr;note141("FAIL IOSurface141 read-unlock");return result;}unlock.value=nullptr;
 result.passed=true;note141("IOSurface141 PASS pixels=%u row-padding=%u row=%lu allocation=%lu direct-render=1 status=4",result.pixels,result.padding,(unsigned long)row,(unsigned long)allocation);
 auto composed=composite141(device,library,texture,surface,colours,queue);
 if(!composed.passed){result.passed=false;result.retained=composed.retained;result.status=composed.status;}
 return result;
}

static GtsMetalResult141 runMetal141(const void *air,size_t bytes,uint64_t registry,void (*note)(const char *)) {
 GtsMetalResult141 result={};gNote141=note;
 native_bridge_metal_problem_hook=problem141;
 @autoreleasepool {
  note141("Metal141 begin official-frontend=1 API=Objective-C registry=%llu desktop=0",(unsigned long long)registry);
  Class base=objc_getClass("_MTLDevice");size_t size=base?class_getInstanceSize(base):0;
  note141("Metal141 base _MTLDevice=%u instance-bytes=%lu expected=536",unsigned(base!=Nil),(unsigned long)size);
  if(!base||size!=536){note141("FAIL Metal141 device-base-ABI");return result;}
  // iPadOS17 MTLAddDevice asserts _deviceArray != NULL before asking the
  // device any protocol or limits. The public default-device query performs
  // the system's dispatch_once setup; nil is valid before our registration.
  gStage141="system-initialize";note141("Metal141 system-initialize begin API=MTLCreateSystemDefaultDevice nil-allowed=1");
  id<MTLDevice> before=MTLCreateSystemDefaultDevice();
  note141("Metal141 system-initialize returned default-present=%u",unsigned(before!=nil));
  gStage141="native-device-open";
  id<MTLDevice> device=native_bridge_metal_open("/usr/libexec/libvulkan_freedreno.dylib","/private/var/ngpu/cache125",registry,missing141);
  if(!device){note141("FAIL Metal141 device-open");return result;}
  diagnostics141("device-open");
  bool conforms=[(id)device conformsToProtocol:@protocol(MTLDevice)];
  Protocol *spi=objc_getProtocol("MTLDeviceSPI");bool privateConforms=spi&&[(id)device conformsToProtocol:spi];
  note141("Metal141 device name=%s protocol=%u SPI=%u max-buffer=%llu",device.name.UTF8String,unsigned(conforms),unsigned(privateConforms),(unsigned long long)device.maxBufferLength);
  if(!conforms||!privateConforms||device.registryID!=registry||device.maxBufferLength<16512){note141("FAIL Metal141 device-queries");return result;}
  void *metal=dlopen("/System/Library/Frameworks/Metal.framework/Metal",RTLD_NOW|RTLD_LOCAL);
  auto add=metal?reinterpret_cast<void (*)(id)>(dlsym(metal,"MTLAddDevice")):nullptr;
  if(!add){note141("FAIL Metal141 MTLAddDevice-export");return result;}
  gStage141="system-registration";note141("Metal141 system-registration begin initialized=1");add(device);
  note141("Metal141 system-registration returned");gStage141="system-default-query";
  id<MTLDevice> selected=MTLCreateSystemDefaultDevice();
  if(selected!=device){note141("FAIL Metal141 system-default-device");return result;}
  note141("Metal141 system-registration PASS default-device=official-frontend process-only=1");
  diagnostics141("registration");
  id<MTLLibrary> library=native_bridge_metal_library_with_air(air,bytes);
  id<MTLFunction> vertex=[library newFunctionWithName:@"colored_vertex"],fragment=[library newFunctionWithName:@"colored_fragment"];
  if(!library||!vertex||!fragment||vertex.functionType!=MTLFunctionTypeVertex||fragment.functionType!=MTLFunctionTypeFragment){note141("FAIL Metal141 AIR-functions");return result;}
  gStage141="pipeline";
  MTLRenderPipelineDescriptor *pd=[MTLRenderPipelineDescriptor new];pd.vertexFunction=vertex;pd.fragmentFunction=fragment;
  pd.colorAttachments[0].pixelFormat=MTLPixelFormatRGBA8Unorm;pd.colorAttachments[0].writeMask=MTLColorWriteMaskAll;
  NSError *error=nil;note141("Metal141 pipeline begin");id<MTLRenderPipelineState> pipeline=[device newRenderPipelineStateWithDescriptor:pd error:&error];
  if(!pipeline||error){note141("FAIL Metal141 pipeline %s",error.localizedDescription.UTF8String?:"nil pipeline");return result;}note141("Metal141 pipeline ok");
  diagnostics141("pipeline");
  gStage141="resources-and-encoding";
  const float positions[12]={-.5f,-.5f,.5f,-.5f,.5f,.5f,-.5f,-.5f,.5f,.5f,-.5f,.5f};
  const float colors[24]={1,0,0,1,1,0,0,1,1,0,0,1,1,0,0,1,1,0,0,1,1,0,0,1};
  uint8_t vertexBytes[4096],colorBytes[4096],readbackBytes[16512];memset(vertexBytes,0x6d,sizeof vertexBytes);memset(colorBytes,0x3b,sizeof colorBytes);memset(readbackBytes,0xa5,sizeof readbackBytes);
  memcpy(vertexBytes+64,positions,sizeof positions);memcpy(colorBytes+64,colors,sizeof colors);
  id<MTLBuffer> vertices=[device newBufferWithBytes:vertexBytes length:sizeof vertexBytes options:MTLResourceStorageModeShared];
  id<MTLBuffer> colours=[device newBufferWithBytes:colorBytes length:sizeof colorBytes options:MTLResourceStorageModeShared];
  id<MTLBuffer> readback=[device newBufferWithBytes:readbackBytes length:sizeof readbackBytes options:MTLResourceStorageModeShared];
  MTLTextureDescriptor *td=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA8Unorm width:64 height:64 mipmapped:NO];td.storageMode=MTLStorageModePrivate;td.usage=MTLTextureUsageRenderTarget;
  id<MTLTexture> texture=[device newTextureWithDescriptor:td];id<MTLCommandQueue> queue=[device newCommandQueue];
  if(!vertices||!colours||!readback||!texture||!queue||vertices.length!=4096||colours.length!=4096||readback.length!=16512||!vertices.contents||!colours.contents||!readback.contents||texture.width!=64||texture.height!=64||texture.pixelFormat!=MTLPixelFormatRGBA8Unorm){note141("FAIL Metal141 resources");return result;}
  id<MTLCommandBuffer> command=[queue commandBuffer];if(!command){note141("FAIL Metal141 command-buffer");return result;}
  MTLRenderPassDescriptor *pass=[MTLRenderPassDescriptor renderPassDescriptor];pass.colorAttachments[0].texture=texture;pass.colorAttachments[0].loadAction=MTLLoadActionClear;pass.colorAttachments[0].storeAction=MTLStoreActionStore;pass.colorAttachments[0].clearColor=MTLClearColorMake(0,0,1,1);
  id<MTLRenderCommandEncoder> encoder=[command renderCommandEncoderWithDescriptor:pass];if(!encoder){note141("FAIL Metal141 render-encoder");return result;}
  [encoder setRenderPipelineState:pipeline];[encoder setVertexBuffer:vertices offset:64 atIndex:0];[encoder setVertexBuffer:colours offset:64 atIndex:1];
  [encoder setViewport:(MTLViewport){0,0,64,64,0,1}];[encoder setScissorRect:(MTLScissorRect){0,0,64,64}];[encoder setCullMode:MTLCullModeNone];[encoder setTriangleFillMode:MTLTriangleFillModeFill];
  [encoder drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:6];[encoder endEncoding];
  id<MTLBlitCommandEncoder> blit=[command blitCommandEncoder];if(!blit){note141("FAIL Metal141 blit-encoder");return result;}
  [blit copyFromTexture:texture sourceSlice:0 sourceLevel:0 sourceOrigin:MTLOriginMake(0,0,0) sourceSize:MTLSizeMake(64,64,1) toBuffer:readback destinationOffset:64 destinationBytesPerRow:256 destinationBytesPerImage:16384];[blit endEncoding];
  dispatch_semaphore_t done=dispatch_semaphore_create(0);if(!done){note141("FAIL Metal141 completion-semaphore");return result;}
  [command addCompletedHandler:^(id<MTLCommandBuffer>){dispatch_semaphore_signal(done);}];
  // Keep explicit owners before commit too: an Objective-C exception after
  // submission must not unwind the last application references to live work.
  gRetained141=[NSMutableArray arrayWithObjects:device,library,vertex,fragment,pipeline,vertices,colours,readback,texture,queue,command,encoder,blit,nil];
  gStage141="commit-and-completion";
  note141("Metal141 commit begin wait-ms=10000");result.committed=true;[command commit];
  long waited=dispatch_semaphore_wait(done,dispatch_time(DISPATCH_TIME_NOW,10000ull*NSEC_PER_MSEC));result.status=command.status;
  note141("Metal141 completion wait=%ld status=%llu",waited,(unsigned long long)result.status);
  if(waited){
   // Keep every object even if the GPU is complete but completion delivery is
   // still pending. The callback owns its semaphore and references no stack.
   gRetained141=[NSMutableArray arrayWithObjects:device,library,vertex,fragment,pipeline,vertices,colours,readback,texture,queue,command,encoder,blit,nil];
   result.retained=true;note141("FAIL Metal141 timeout all-owners-retained=1");return result;
  }
  gRetained141=nil;gStage141="completed-verification";
  if(result.status!=MTLCommandBufferStatusCompleted||command.error||gMissing141){note141("FAIL Metal141 command status=%llu reason=%s",(unsigned long long)result.status,command.error.localizedDescription.UTF8String?:"missing selector or incomplete");return result;}
  auto out=static_cast<const volatile uint8_t *>(readback.contents);auto vp=static_cast<const volatile uint8_t *>(vertices.contents);auto cp=static_cast<const volatile uint8_t *>(colours.contents);
  if(!out||!vp||!cp){note141("FAIL Metal141 completed-views");return result;}
  for(unsigned i=0;i<4096;++i)if(vp[i]!=vertexBytes[i]||cp[i]!=colorBytes[i]){note141("FAIL Metal141 vertex-bytes index=%u",i);return result;}
  for(unsigned i=0;i<64;++i){if(out[i]!=0xa5||out[16448+i]!=0xa5){note141("FAIL Metal141 readback-guard index=%u",i);return result;}result.guards+=2;}
  for(unsigned y=0;y<64;++y)for(unsigned x=0;x<64;++x){bool red=x>=16&&x<48&&y>=16&&y<48;unsigned at=64+4*(64*y+x);
   if(out[at]!=(red?255:0)||out[at+1]!=0||out[at+2]!=(red?0:255)||out[at+3]!=255){note141("FAIL Metal141 pixel=%u,%u actual=%u,%u,%u,%u",x,y,unsigned(out[at]),unsigned(out[at+1]),unsigned(out[at+2]),unsigned(out[at+3]));return result;}++result.pixels;}
  auto surfaceResult=surface141(device,library,pipeline,vertices,colours,queue);
  if(!surfaceResult.passed){result.retained=surfaceResult.retained;result.status=surfaceResult.status;return result;}
  // Verify the input guards once more after rendering into imported pages.
  for(unsigned i=0;i<4096;++i)if(vp[i]!=vertexBytes[i]||cp[i]!=colorBytes[i]){note141("FAIL IOSurface141 vertex-data-changed index=%u",i);return result;}
  char problem[200]={};uint64_t total=native_bridge_metal_first_problem(problem,sizeof problem);problem[sizeof problem-1]=0;
  unsigned realEvents=gRealEvents141.load(),missing=gMissing141.load();unsigned failure=gtsMetalDiagnosticFailure138(problem,realEvents,missing);
  diagnostics141("verification");
  if(failure){note141("FAIL Metal141 diagnostics mask=%u total=%llu real-events=%u missing=%u text=%s",failure,(unsigned long long)total,realEvents,missing,problem);return result;}
  note141("Metal141 notices total=%llu actionable=0 real-events=0 missing=0",(unsigned long long)total);
  presentInfo141();
  result.passed=true;note141("Metal141 PASS pixels=%u red=1024 blue=3072 guards=%u vertex-bytes=8192 status=4 API=Objective-C desktop=0",result.pixels,result.guards);
 }
 return result;
}

extern "C" GtsMetalResult141 gtsRunMetal141(const void *air,size_t bytes,uint64_t registry,void (*note)(const char *)) {
 @try {return runMetal141(air,bytes,registry,note);}
 @catch(NSException *exception) {
  // Report the real exception. Never turn a failed registration into a pass.
  note141("FAIL Metal141 exception stage=%s name=%s reason=%s",gStage141,exception.name.UTF8String?:"?",exception.reason.UTF8String?:"?");
  GtsMetalResult141 failed={};failed.retained=(gRetained141!=nil);return failed;
 }
}
