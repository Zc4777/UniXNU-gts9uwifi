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
#include "GtsMetalProbe140.h"
#include "NativeBridgeMetalFrontend.h"
static void (*gNote140)(const char *);
static NSMutableArray *gRetained140;
static std::atomic<unsigned> gMissing140,gRealEvents140;
static const char *gStage140="entry";
static void note140(const char *format,...) {
 char text[224];va_list args;va_start(args,format);vsnprintf(text,sizeof text,format,args);va_end(args);if(gNote140)gNote140(text);
}
// Runs under the frontend's problem lock: never call its status/query APIs
// from this hook. Only publish the real text to the board's existing log path.
static void problem140(const char *text){++gRealEvents140;note140("FAIL Metal140 real-problem=%s",text?text:"<null>");}
static void diagnostics140(const char *stage){
 char text[200]={};uint64_t total=native_bridge_metal_first_problem(text,sizeof text);text[sizeof text-1]=0;
 note140("Metal140 diagnostics stage=%s total=%llu real-events=%u missing=%u actionable=%u",stage,(unsigned long long)total,gRealEvents140.load(),gMissing140.load(),unsigned(text[0]!=0));
 if(text[0])note140("Metal140 real-text=%s",text);
}
static void missing140(const char *cls,const char *selector){++gMissing140;note140("FAIL Metal140 missing class=%s selector=%s",cls,selector);}
static bool surfaceService140() {
 void *library=dlopen("/System/Library/Frameworks/IOKit.framework/IOKit",RTLD_NOW|RTLD_LOCAL);
 auto match=library?reinterpret_cast<decltype(&IOServiceMatching)>(dlsym(library,"IOServiceMatching")):nullptr;
 auto lookup=library?reinterpret_cast<decltype(&IOServiceGetMatchingService)>(dlsym(library,"IOServiceGetMatchingService")):nullptr;
 auto open=library?reinterpret_cast<decltype(&IOServiceOpen)>(dlsym(library,"IOServiceOpen")):nullptr;
 auto close=library?reinterpret_cast<decltype(&IOServiceClose)>(dlsym(library,"IOServiceClose")):nullptr;
 auto release=library?reinterpret_cast<decltype(&IOObjectRelease)>(dlsym(library,"IOObjectRelease")):nullptr;
 if(!match||!lookup||!open||!close||!release){note140("FAIL IOSurface140 service-exports");return false;}
 io_service_t service=lookup(MACH_PORT_NULL,match("IOSurfaceRoot"));
 if(!service){note140("FAIL IOSurface140 service-not-found class=IOSurfaceRoot");return false;}
 io_connect_t connection=0;kern_return_t status=open(service,mach_task_self(),0,&connection);
 release(service);
 note140("IOSurface140 service-open status=%x connection=%u expected-client=IOSurfaceRootUserClient",unsigned(status),unsigned(connection!=0));
 if(status||!connection){if(connection)close(connection);return false;}
 kern_return_t closed=close(connection);note140("IOSurface140 service-close status=%x",unsigned(closed));
 return !closed;
}

struct GtsSurfaceResult140 {bool passed,retained;unsigned pixels,padding;uint64_t status;};
static IOSurfaceRef gSurfaceRetained140;
static GtsSurfaceResult140 surface140(id<MTLDevice> device,id<MTLRenderPipelineState> pipeline,id<MTLBuffer> vertices,id<MTLBuffer> colours,id<MTLCommandQueue> queue) {
 GtsSurfaceResult140 result={};gStage140="IOSurface-service-open";
 if(!surfaceService140())return result;
 gStage140="IOSurface-create";
 note140("IOSurface140 create begin width=64 height=64 row=320 bytes-per-element=4 format=RGBA explicit-service-grant=1");
 IOSurfaceRef surface=IOSurfaceCreate((__bridge CFDictionaryRef)@{
  (id)kIOSurfaceWidth:@64,(id)kIOSurfaceHeight:@64,(id)kIOSurfaceBytesPerElement:@4,
  (id)kIOSurfaceBytesPerRow:@320,(id)kIOSurfacePixelFormat:@((uint32_t)0x52474241)});
 if(!surface){note140("FAIL IOSurface140 create");return result;}
 struct Owner {IOSurfaceRef value;~Owner(){if(value)CFRelease(value);}} owner{surface};
 size_t row=IOSurfaceGetBytesPerRow(surface),allocation=IOSurfaceGetAllocSize(surface);void *base=IOSurfaceGetBaseAddress(surface);
 note140("IOSurface140 layout width=%lu height=%lu row=%lu alloc=%lu page-aligned=%u",(unsigned long)IOSurfaceGetWidth(surface),(unsigned long)IOSurfaceGetHeight(surface),(unsigned long)row,(unsigned long)allocation,unsigned(base&&!((uintptr_t)base&4095)));
 if(IOSurfaceGetWidth(surface)!=64||IOSurfaceGetHeight(surface)!=64||IOSurfaceGetBytesPerElement(surface)!=4||IOSurfaceGetPixelFormat(surface)!=0x52474241||row!=320||allocation<row*64||allocation>65536||(allocation&4095)||!base||((uintptr_t)base&4095)){note140("FAIL IOSurface140 layout");return result;}
 if(IOSurfaceLock(surface,0,nullptr)){note140("FAIL IOSurface140 initial-lock");return result;}
 memset(base,0xa5,allocation);
 if(IOSurfaceUnlock(surface,0,nullptr)){note140("FAIL IOSurface140 initial-unlock");return result;}
 gStage140="IOSurface-import";
 auto descriptor=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA8Unorm width:64 height:64 mipmapped:NO];descriptor.storageMode=MTLStorageModeShared;descriptor.usage=MTLTextureUsageRenderTarget|MTLTextureUsageShaderRead;
 id<MTLTexture> texture=[device newTextureWithDescriptor:descriptor iosurface:surface plane:0];
 if(!texture||texture.iosurface!=surface||texture.width!=64||texture.height!=64||texture.pixelFormat!=MTLPixelFormatRGBA8Unorm){note140("FAIL IOSurface140 import-texture");return result;}
 note140("IOSurface140 import-texture ok real-surface=1 shared=1");
 id<MTLCommandBuffer> command=[queue commandBuffer];if(!command){note140("FAIL IOSurface140 command");return result;}
 auto pass=[MTLRenderPassDescriptor renderPassDescriptor];pass.colorAttachments[0].texture=texture;pass.colorAttachments[0].loadAction=MTLLoadActionClear;pass.colorAttachments[0].storeAction=MTLStoreActionStore;pass.colorAttachments[0].clearColor=MTLClearColorMake(0,0,1,1);
 id<MTLRenderCommandEncoder> encoder=[command renderCommandEncoderWithDescriptor:pass];if(!encoder){note140("FAIL IOSurface140 encoder");return result;}
 [encoder setRenderPipelineState:pipeline];[encoder setVertexBuffer:vertices offset:64 atIndex:0];[encoder setVertexBuffer:colours offset:64 atIndex:1];
 [encoder setViewport:(MTLViewport){0,0,64,64,0,1}];[encoder setScissorRect:(MTLScissorRect){0,0,64,64}];[encoder setCullMode:MTLCullModeNone];[encoder setTriangleFillMode:MTLTriangleFillModeFill];
 [encoder drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:6];[encoder endEncoding];
 dispatch_semaphore_t done=dispatch_semaphore_create(0);if(!done){note140("FAIL IOSurface140 semaphore");return result;}
 [command addCompletedHandler:^(id<MTLCommandBuffer>){dispatch_semaphore_signal(done);}];
 // The frontend's imported buffer owns a surface reference too. Keep an
 // explicit one until the completion handler is delivered, including timeout.
 gRetained140=[NSMutableArray arrayWithObjects:device,pipeline,vertices,colours,texture,queue,command,encoder,nil];
 gSurfaceRetained140=(IOSurfaceRef)CFRetain(surface);gStage140="IOSurface-commit-completion";
 note140("IOSurface140 commit begin timeout-ms=10000 direct-target=1");[command commit];
 long waited=dispatch_semaphore_wait(done,dispatch_time(DISPATCH_TIME_NOW,10000ull*NSEC_PER_MSEC));result.status=command.status;
 note140("IOSurface140 completion wait=%ld status=%llu",waited,(unsigned long long)result.status);
 if(waited){result.retained=true;note140("FAIL IOSurface140 timeout all-owners-retained=1");return result;}
 gRetained140=nil;CFRelease(gSurfaceRetained140);gSurfaceRetained140=nullptr;
 if(result.status!=MTLCommandBufferStatusCompleted||command.error){note140("FAIL IOSurface140 command-error %s",command.error.localizedDescription.UTF8String?:"incomplete");return result;}
 gStage140="IOSurface-CPU-verification";
 if(IOSurfaceLock(surface,kIOSurfaceLockReadOnly,nullptr)){note140("FAIL IOSurface140 read-lock");return result;}
 struct Unlock {IOSurfaceRef value;~Unlock(){if(value)(void)IOSurfaceUnlock(value,kIOSurfaceLockReadOnly,nullptr);}} unlock{surface};
 auto out=static_cast<const volatile uint8_t *>(IOSurfaceGetBaseAddress(surface));
 if(!out||IOSurfaceGetBytesPerRow(surface)!=row||IOSurfaceGetAllocSize(surface)!=allocation){note140("FAIL IOSurface140 completed-layout");return result;}
 for(unsigned y=0;y<64;++y)for(unsigned x=0;x<64;++x){bool red=x>=16&&x<48&&y>=16&&y<48;size_t at=row*y+4*x;
  if(out[at]!=(red?255:0)||out[at+1]!=0||out[at+2]!=(red?0:255)||out[at+3]!=255){note140("FAIL IOSurface140 pixel=%u,%u actual=%u,%u,%u,%u",x,y,unsigned(out[at]),unsigned(out[at+1]),unsigned(out[at+2]),unsigned(out[at+3]));return result;}++result.pixels;}
 for(size_t at=0;at<allocation;++at)if(at>=row*64||at%row>=256){if(out[at]!=0xa5){note140("FAIL IOSurface140 padding-offset=%lu actual=%u",(unsigned long)at,unsigned(out[at]));return result;}++result.padding;}
 if(IOSurfaceUnlock(surface,kIOSurfaceLockReadOnly,nullptr)){unlock.value=nullptr;note140("FAIL IOSurface140 read-unlock");return result;}unlock.value=nullptr;
 result.passed=true;note140("IOSurface140 PASS pixels=%u row-padding=%u row=%lu allocation=%lu direct-render=1 status=4",result.pixels,result.padding,(unsigned long)row,(unsigned long)allocation);
 return result;
}

static GtsMetalResult140 runMetal140(const void *air,size_t bytes,uint64_t registry,void (*note)(const char *)) {
 GtsMetalResult140 result={};gNote140=note;
 native_bridge_metal_problem_hook=problem140;
 @autoreleasepool {
  note140("Metal140 begin official-frontend=1 API=Objective-C registry=%llu desktop=0",(unsigned long long)registry);
  Class base=objc_getClass("_MTLDevice");size_t size=base?class_getInstanceSize(base):0;
  note140("Metal140 base _MTLDevice=%u instance-bytes=%lu expected=536",unsigned(base!=Nil),(unsigned long)size);
  if(!base||size!=536){note140("FAIL Metal140 device-base-ABI");return result;}
  // iPadOS17 MTLAddDevice asserts _deviceArray != NULL before asking the
  // device any protocol or limits. The public default-device query performs
  // the system's dispatch_once setup; nil is valid before our registration.
  gStage140="system-initialize";note140("Metal140 system-initialize begin API=MTLCreateSystemDefaultDevice nil-allowed=1");
  id<MTLDevice> before=MTLCreateSystemDefaultDevice();
  note140("Metal140 system-initialize returned default-present=%u",unsigned(before!=nil));
  gStage140="native-device-open";
  id<MTLDevice> device=native_bridge_metal_open("/usr/libexec/libvulkan_freedreno.dylib","/private/var/ngpu/cache125",registry,missing140);
  if(!device){note140("FAIL Metal140 device-open");return result;}
  diagnostics140("device-open");
  bool conforms=[(id)device conformsToProtocol:@protocol(MTLDevice)];
  Protocol *spi=objc_getProtocol("MTLDeviceSPI");bool privateConforms=spi&&[(id)device conformsToProtocol:spi];
  note140("Metal140 device name=%s protocol=%u SPI=%u max-buffer=%llu",device.name.UTF8String,unsigned(conforms),unsigned(privateConforms),(unsigned long long)device.maxBufferLength);
  if(!conforms||!privateConforms||device.registryID!=registry||device.maxBufferLength<16512){note140("FAIL Metal140 device-queries");return result;}
  void *metal=dlopen("/System/Library/Frameworks/Metal.framework/Metal",RTLD_NOW|RTLD_LOCAL);
  auto add=metal?reinterpret_cast<void (*)(id)>(dlsym(metal,"MTLAddDevice")):nullptr;
  if(!add){note140("FAIL Metal140 MTLAddDevice-export");return result;}
  gStage140="system-registration";note140("Metal140 system-registration begin initialized=1");add(device);
  note140("Metal140 system-registration returned");gStage140="system-default-query";
  id<MTLDevice> selected=MTLCreateSystemDefaultDevice();
  if(selected!=device){note140("FAIL Metal140 system-default-device");return result;}
  note140("Metal140 system-registration PASS default-device=official-frontend process-only=1");
  diagnostics140("registration");
  id<MTLLibrary> library=native_bridge_metal_library_with_air(air,bytes);
  id<MTLFunction> vertex=[library newFunctionWithName:@"colored_vertex"],fragment=[library newFunctionWithName:@"colored_fragment"];
  if(!library||!vertex||!fragment||vertex.functionType!=MTLFunctionTypeVertex||fragment.functionType!=MTLFunctionTypeFragment){note140("FAIL Metal140 AIR-functions");return result;}
  gStage140="pipeline";
  MTLRenderPipelineDescriptor *pd=[MTLRenderPipelineDescriptor new];pd.vertexFunction=vertex;pd.fragmentFunction=fragment;
  pd.colorAttachments[0].pixelFormat=MTLPixelFormatRGBA8Unorm;pd.colorAttachments[0].writeMask=MTLColorWriteMaskAll;
  NSError *error=nil;note140("Metal140 pipeline begin");id<MTLRenderPipelineState> pipeline=[device newRenderPipelineStateWithDescriptor:pd error:&error];
  if(!pipeline||error){note140("FAIL Metal140 pipeline %s",error.localizedDescription.UTF8String?:"nil pipeline");return result;}note140("Metal140 pipeline ok");
  diagnostics140("pipeline");
  gStage140="resources-and-encoding";
  const float positions[12]={-.5f,-.5f,.5f,-.5f,.5f,.5f,-.5f,-.5f,.5f,.5f,-.5f,.5f};
  const float colors[24]={1,0,0,1,1,0,0,1,1,0,0,1,1,0,0,1,1,0,0,1,1,0,0,1};
  uint8_t vertexBytes[4096],colorBytes[4096],readbackBytes[16512];memset(vertexBytes,0x6d,sizeof vertexBytes);memset(colorBytes,0x3b,sizeof colorBytes);memset(readbackBytes,0xa5,sizeof readbackBytes);
  memcpy(vertexBytes+64,positions,sizeof positions);memcpy(colorBytes+64,colors,sizeof colors);
  id<MTLBuffer> vertices=[device newBufferWithBytes:vertexBytes length:sizeof vertexBytes options:MTLResourceStorageModeShared];
  id<MTLBuffer> colours=[device newBufferWithBytes:colorBytes length:sizeof colorBytes options:MTLResourceStorageModeShared];
  id<MTLBuffer> readback=[device newBufferWithBytes:readbackBytes length:sizeof readbackBytes options:MTLResourceStorageModeShared];
  MTLTextureDescriptor *td=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA8Unorm width:64 height:64 mipmapped:NO];td.storageMode=MTLStorageModePrivate;td.usage=MTLTextureUsageRenderTarget;
  id<MTLTexture> texture=[device newTextureWithDescriptor:td];id<MTLCommandQueue> queue=[device newCommandQueue];
  if(!vertices||!colours||!readback||!texture||!queue||vertices.length!=4096||colours.length!=4096||readback.length!=16512||!vertices.contents||!colours.contents||!readback.contents||texture.width!=64||texture.height!=64||texture.pixelFormat!=MTLPixelFormatRGBA8Unorm){note140("FAIL Metal140 resources");return result;}
  id<MTLCommandBuffer> command=[queue commandBuffer];if(!command){note140("FAIL Metal140 command-buffer");return result;}
  MTLRenderPassDescriptor *pass=[MTLRenderPassDescriptor renderPassDescriptor];pass.colorAttachments[0].texture=texture;pass.colorAttachments[0].loadAction=MTLLoadActionClear;pass.colorAttachments[0].storeAction=MTLStoreActionStore;pass.colorAttachments[0].clearColor=MTLClearColorMake(0,0,1,1);
  id<MTLRenderCommandEncoder> encoder=[command renderCommandEncoderWithDescriptor:pass];if(!encoder){note140("FAIL Metal140 render-encoder");return result;}
  [encoder setRenderPipelineState:pipeline];[encoder setVertexBuffer:vertices offset:64 atIndex:0];[encoder setVertexBuffer:colours offset:64 atIndex:1];
  [encoder setViewport:(MTLViewport){0,0,64,64,0,1}];[encoder setScissorRect:(MTLScissorRect){0,0,64,64}];[encoder setCullMode:MTLCullModeNone];[encoder setTriangleFillMode:MTLTriangleFillModeFill];
  [encoder drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:6];[encoder endEncoding];
  id<MTLBlitCommandEncoder> blit=[command blitCommandEncoder];if(!blit){note140("FAIL Metal140 blit-encoder");return result;}
  [blit copyFromTexture:texture sourceSlice:0 sourceLevel:0 sourceOrigin:MTLOriginMake(0,0,0) sourceSize:MTLSizeMake(64,64,1) toBuffer:readback destinationOffset:64 destinationBytesPerRow:256 destinationBytesPerImage:16384];[blit endEncoding];
  dispatch_semaphore_t done=dispatch_semaphore_create(0);if(!done){note140("FAIL Metal140 completion-semaphore");return result;}
  [command addCompletedHandler:^(id<MTLCommandBuffer>){dispatch_semaphore_signal(done);}];
  // Keep explicit owners before commit too: an Objective-C exception after
  // submission must not unwind the last application references to live work.
  gRetained140=[NSMutableArray arrayWithObjects:device,library,vertex,fragment,pipeline,vertices,colours,readback,texture,queue,command,encoder,blit,nil];
  gStage140="commit-and-completion";
  note140("Metal140 commit begin wait-ms=10000");result.committed=true;[command commit];
  long waited=dispatch_semaphore_wait(done,dispatch_time(DISPATCH_TIME_NOW,10000ull*NSEC_PER_MSEC));result.status=command.status;
  note140("Metal140 completion wait=%ld status=%llu",waited,(unsigned long long)result.status);
  if(waited){
   // Keep every object even if the GPU is complete but completion delivery is
   // still pending. The callback owns its semaphore and references no stack.
   gRetained140=[NSMutableArray arrayWithObjects:device,library,vertex,fragment,pipeline,vertices,colours,readback,texture,queue,command,encoder,blit,nil];
   result.retained=true;note140("FAIL Metal140 timeout all-owners-retained=1");return result;
  }
  gRetained140=nil;gStage140="completed-verification";
  if(result.status!=MTLCommandBufferStatusCompleted||command.error||gMissing140){note140("FAIL Metal140 command status=%llu reason=%s",(unsigned long long)result.status,command.error.localizedDescription.UTF8String?:"missing selector or incomplete");return result;}
  auto out=static_cast<const volatile uint8_t *>(readback.contents);auto vp=static_cast<const volatile uint8_t *>(vertices.contents);auto cp=static_cast<const volatile uint8_t *>(colours.contents);
  if(!out||!vp||!cp){note140("FAIL Metal140 completed-views");return result;}
  for(unsigned i=0;i<4096;++i)if(vp[i]!=vertexBytes[i]||cp[i]!=colorBytes[i]){note140("FAIL Metal140 vertex-bytes index=%u",i);return result;}
  for(unsigned i=0;i<64;++i){if(out[i]!=0xa5||out[16448+i]!=0xa5){note140("FAIL Metal140 readback-guard index=%u",i);return result;}result.guards+=2;}
  for(unsigned y=0;y<64;++y)for(unsigned x=0;x<64;++x){bool red=x>=16&&x<48&&y>=16&&y<48;unsigned at=64+4*(64*y+x);
   if(out[at]!=(red?255:0)||out[at+1]!=0||out[at+2]!=(red?0:255)||out[at+3]!=255){note140("FAIL Metal140 pixel=%u,%u actual=%u,%u,%u,%u",x,y,unsigned(out[at]),unsigned(out[at+1]),unsigned(out[at+2]),unsigned(out[at+3]));return result;}++result.pixels;}
  auto surfaceResult=surface140(device,pipeline,vertices,colours,queue);
  if(!surfaceResult.passed){result.retained=surfaceResult.retained;result.status=surfaceResult.status;return result;}
  // Verify the input guards once more after rendering into imported pages.
  for(unsigned i=0;i<4096;++i)if(vp[i]!=vertexBytes[i]||cp[i]!=colorBytes[i]){note140("FAIL IOSurface140 vertex-data-changed index=%u",i);return result;}
  char problem[200]={};uint64_t total=native_bridge_metal_first_problem(problem,sizeof problem);problem[sizeof problem-1]=0;
  unsigned realEvents=gRealEvents140.load(),missing=gMissing140.load();unsigned failure=gtsMetalDiagnosticFailure138(problem,realEvents,missing);
  diagnostics140("verification");
  if(failure){note140("FAIL Metal140 diagnostics mask=%u total=%llu real-events=%u missing=%u text=%s",failure,(unsigned long long)total,realEvents,missing,problem);return result;}
  note140("Metal140 notices total=%llu actionable=0 real-events=0 missing=0",(unsigned long long)total);
  result.passed=true;note140("Metal140 PASS pixels=%u red=1024 blue=3072 guards=%u vertex-bytes=8192 status=4 API=Objective-C desktop=0",result.pixels,result.guards);
 }
 return result;
}

extern "C" GtsMetalResult140 gtsRunMetal140(const void *air,size_t bytes,uint64_t registry,void (*note)(const char *)) {
 @try {return runMetal140(air,bytes,registry,note);}
 @catch(NSException *exception) {
  // Report the real exception. Never turn a failed registration into a pass.
  note140("FAIL Metal140 exception stage=%s name=%s reason=%s",gStage140,exception.name.UTF8String?:"?",exception.reason.UTF8String?:"?");
  GtsMetalResult140 failed={};failed.retained=(gRetained140!=nil);return failed;
 }
}
