#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#import <IOSurface/IOSurfaceRef.h>
#import <objc/runtime.h>
#include <dispatch/dispatch.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#include <dlfcn.h>
#include <atomic>
#include "GtsMetalDiagnostics138.h"
#include "GtsMetalProbe139.h"
#include "NativeBridgeMetalFrontend.h"
static void (*gNote139)(const char *);
static NSMutableArray *gRetained139;
static std::atomic<unsigned> gMissing139,gRealEvents139;
static const char *gStage139="entry";
static void note139(const char *format,...) {
 char text[224];va_list args;va_start(args,format);vsnprintf(text,sizeof text,format,args);va_end(args);if(gNote139)gNote139(text);
}
// Runs under the frontend's problem lock: never call its status/query APIs
// from this hook. Only publish the real text to the board's existing log path.
static void problem139(const char *text){++gRealEvents139;note139("FAIL Metal139 real-problem=%s",text?text:"<null>");}
static void diagnostics139(const char *stage){
 char text[200]={};uint64_t total=native_bridge_metal_first_problem(text,sizeof text);text[sizeof text-1]=0;
 note139("Metal139 diagnostics stage=%s total=%llu real-events=%u missing=%u actionable=%u",stage,(unsigned long long)total,gRealEvents139.load(),gMissing139.load(),unsigned(text[0]!=0));
 if(text[0])note139("Metal139 real-text=%s",text);
}
static void missing139(const char *cls,const char *selector){++gMissing139;note139("FAIL Metal139 missing class=%s selector=%s",cls,selector);}
struct GtsSurfaceResult139 {bool passed,retained;unsigned pixels,padding;uint64_t status;};
static IOSurfaceRef gSurfaceRetained139;
static GtsSurfaceResult139 surface139(id<MTLDevice> device,id<MTLRenderPipelineState> pipeline,id<MTLBuffer> vertices,id<MTLBuffer> colours,id<MTLCommandQueue> queue) {
 GtsSurfaceResult139 result={};gStage139="IOSurface-create";
 IOSurfaceRef surface=IOSurfaceCreate((__bridge CFDictionaryRef)@{
  (id)kIOSurfaceWidth:@64,(id)kIOSurfaceHeight:@64,(id)kIOSurfaceBytesPerElement:@4,
  (id)kIOSurfaceBytesPerRow:@320,(id)kIOSurfacePixelFormat:@((uint32_t)0x52474241)});
 if(!surface){note139("FAIL IOSurface139 create");return result;}
 struct Owner {IOSurfaceRef value;~Owner(){if(value)CFRelease(value);}} owner{surface};
 size_t row=IOSurfaceGetBytesPerRow(surface),allocation=IOSurfaceGetAllocSize(surface);void *base=IOSurfaceGetBaseAddress(surface);
 note139("IOSurface139 layout width=%lu height=%lu row=%lu alloc=%lu page-aligned=%u",(unsigned long)IOSurfaceGetWidth(surface),(unsigned long)IOSurfaceGetHeight(surface),(unsigned long)row,(unsigned long)allocation,unsigned(base&&!((uintptr_t)base&4095)));
 if(IOSurfaceGetWidth(surface)!=64||IOSurfaceGetHeight(surface)!=64||IOSurfaceGetBytesPerElement(surface)!=4||IOSurfaceGetPixelFormat(surface)!=0x52474241||row!=320||allocation<row*64||allocation>65536||(allocation&4095)||!base||((uintptr_t)base&4095)){note139("FAIL IOSurface139 layout");return result;}
 if(IOSurfaceLock(surface,0,nullptr)){note139("FAIL IOSurface139 initial-lock");return result;}
 memset(base,0xa5,allocation);
 if(IOSurfaceUnlock(surface,0,nullptr)){note139("FAIL IOSurface139 initial-unlock");return result;}
 gStage139="IOSurface-import";
 auto descriptor=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA8Unorm width:64 height:64 mipmapped:NO];descriptor.storageMode=MTLStorageModeShared;descriptor.usage=MTLTextureUsageRenderTarget|MTLTextureUsageShaderRead;
 id<MTLTexture> texture=[device newTextureWithDescriptor:descriptor iosurface:surface plane:0];
 if(!texture||texture.iosurface!=surface||texture.width!=64||texture.height!=64||texture.pixelFormat!=MTLPixelFormatRGBA8Unorm){note139("FAIL IOSurface139 import-texture");return result;}
 note139("IOSurface139 import-texture ok real-surface=1 shared=1");
 id<MTLCommandBuffer> command=[queue commandBuffer];if(!command){note139("FAIL IOSurface139 command");return result;}
 auto pass=[MTLRenderPassDescriptor renderPassDescriptor];pass.colorAttachments[0].texture=texture;pass.colorAttachments[0].loadAction=MTLLoadActionClear;pass.colorAttachments[0].storeAction=MTLStoreActionStore;pass.colorAttachments[0].clearColor=MTLClearColorMake(0,0,1,1);
 id<MTLRenderCommandEncoder> encoder=[command renderCommandEncoderWithDescriptor:pass];if(!encoder){note139("FAIL IOSurface139 encoder");return result;}
 [encoder setRenderPipelineState:pipeline];[encoder setVertexBuffer:vertices offset:64 atIndex:0];[encoder setVertexBuffer:colours offset:64 atIndex:1];
 [encoder setViewport:(MTLViewport){0,0,64,64,0,1}];[encoder setScissorRect:(MTLScissorRect){0,0,64,64}];[encoder setCullMode:MTLCullModeNone];[encoder setTriangleFillMode:MTLTriangleFillModeFill];
 [encoder drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:6];[encoder endEncoding];
 dispatch_semaphore_t done=dispatch_semaphore_create(0);if(!done){note139("FAIL IOSurface139 semaphore");return result;}
 [command addCompletedHandler:^(id<MTLCommandBuffer>){dispatch_semaphore_signal(done);}];
 // The frontend's imported buffer owns a surface reference too. Keep an
 // explicit one until the completion handler is delivered, including timeout.
 gRetained139=[NSMutableArray arrayWithObjects:device,pipeline,vertices,colours,texture,queue,command,encoder,nil];
 gSurfaceRetained139=(IOSurfaceRef)CFRetain(surface);gStage139="IOSurface-commit-completion";
 note139("IOSurface139 commit begin timeout-ms=10000 direct-target=1");[command commit];
 long waited=dispatch_semaphore_wait(done,dispatch_time(DISPATCH_TIME_NOW,10000ull*NSEC_PER_MSEC));result.status=command.status;
 note139("IOSurface139 completion wait=%ld status=%llu",waited,(unsigned long long)result.status);
 if(waited){result.retained=true;note139("FAIL IOSurface139 timeout all-owners-retained=1");return result;}
 gRetained139=nil;CFRelease(gSurfaceRetained139);gSurfaceRetained139=nullptr;
 if(result.status!=MTLCommandBufferStatusCompleted||command.error){note139("FAIL IOSurface139 command-error %s",command.error.localizedDescription.UTF8String?:"incomplete");return result;}
 gStage139="IOSurface-CPU-verification";
 if(IOSurfaceLock(surface,kIOSurfaceLockReadOnly,nullptr)){note139("FAIL IOSurface139 read-lock");return result;}
 struct Unlock {IOSurfaceRef value;~Unlock(){if(value)(void)IOSurfaceUnlock(value,kIOSurfaceLockReadOnly,nullptr);}} unlock{surface};
 auto out=static_cast<const volatile uint8_t *>(IOSurfaceGetBaseAddress(surface));
 if(!out||IOSurfaceGetBytesPerRow(surface)!=row||IOSurfaceGetAllocSize(surface)!=allocation){note139("FAIL IOSurface139 completed-layout");return result;}
 for(unsigned y=0;y<64;++y)for(unsigned x=0;x<64;++x){bool red=x>=16&&x<48&&y>=16&&y<48;size_t at=row*y+4*x;
  if(out[at]!=(red?255:0)||out[at+1]!=0||out[at+2]!=(red?0:255)||out[at+3]!=255){note139("FAIL IOSurface139 pixel=%u,%u actual=%u,%u,%u,%u",x,y,unsigned(out[at]),unsigned(out[at+1]),unsigned(out[at+2]),unsigned(out[at+3]));return result;}++result.pixels;}
 for(size_t at=0;at<allocation;++at)if(at>=row*64||at%row>=256){if(out[at]!=0xa5){note139("FAIL IOSurface139 padding-offset=%lu actual=%u",(unsigned long)at,unsigned(out[at]));return result;}++result.padding;}
 if(IOSurfaceUnlock(surface,kIOSurfaceLockReadOnly,nullptr)){unlock.value=nullptr;note139("FAIL IOSurface139 read-unlock");return result;}unlock.value=nullptr;
 result.passed=true;note139("IOSurface139 PASS pixels=%u row-padding=%u row=%lu allocation=%lu direct-render=1 status=4",result.pixels,result.padding,(unsigned long)row,(unsigned long)allocation);
 return result;
}

static GtsMetalResult139 runMetal139(const void *air,size_t bytes,uint64_t registry,void (*note)(const char *)) {
 GtsMetalResult139 result={};gNote139=note;
 native_bridge_metal_problem_hook=problem139;
 @autoreleasepool {
  note139("Metal139 begin official-frontend=1 API=Objective-C registry=%llu desktop=0",(unsigned long long)registry);
  Class base=objc_getClass("_MTLDevice");size_t size=base?class_getInstanceSize(base):0;
  note139("Metal139 base _MTLDevice=%u instance-bytes=%lu expected=536",unsigned(base!=Nil),(unsigned long)size);
  if(!base||size!=536){note139("FAIL Metal139 device-base-ABI");return result;}
  // iPadOS17 MTLAddDevice asserts _deviceArray != NULL before asking the
  // device any protocol or limits. The public default-device query performs
  // the system's dispatch_once setup; nil is valid before our registration.
  gStage139="system-initialize";note139("Metal139 system-initialize begin API=MTLCreateSystemDefaultDevice nil-allowed=1");
  id<MTLDevice> before=MTLCreateSystemDefaultDevice();
  note139("Metal139 system-initialize returned default-present=%u",unsigned(before!=nil));
  gStage139="native-device-open";
  id<MTLDevice> device=native_bridge_metal_open("/usr/libexec/libvulkan_freedreno.dylib","/private/var/ngpu/cache125",registry,missing139);
  if(!device){note139("FAIL Metal139 device-open");return result;}
  diagnostics139("device-open");
  bool conforms=[(id)device conformsToProtocol:@protocol(MTLDevice)];
  Protocol *spi=objc_getProtocol("MTLDeviceSPI");bool privateConforms=spi&&[(id)device conformsToProtocol:spi];
  note139("Metal139 device name=%s protocol=%u SPI=%u max-buffer=%llu",device.name.UTF8String,unsigned(conforms),unsigned(privateConforms),(unsigned long long)device.maxBufferLength);
  if(!conforms||!privateConforms||device.registryID!=registry||device.maxBufferLength<16512){note139("FAIL Metal139 device-queries");return result;}
  void *metal=dlopen("/System/Library/Frameworks/Metal.framework/Metal",RTLD_NOW|RTLD_LOCAL);
  auto add=metal?reinterpret_cast<void (*)(id)>(dlsym(metal,"MTLAddDevice")):nullptr;
  if(!add){note139("FAIL Metal139 MTLAddDevice-export");return result;}
  gStage139="system-registration";note139("Metal139 system-registration begin initialized=1");add(device);
  note139("Metal139 system-registration returned");gStage139="system-default-query";
  id<MTLDevice> selected=MTLCreateSystemDefaultDevice();
  if(selected!=device){note139("FAIL Metal139 system-default-device");return result;}
  note139("Metal139 system-registration PASS default-device=official-frontend process-only=1");
  diagnostics139("registration");
  id<MTLLibrary> library=native_bridge_metal_library_with_air(air,bytes);
  id<MTLFunction> vertex=[library newFunctionWithName:@"colored_vertex"],fragment=[library newFunctionWithName:@"colored_fragment"];
  if(!library||!vertex||!fragment||vertex.functionType!=MTLFunctionTypeVertex||fragment.functionType!=MTLFunctionTypeFragment){note139("FAIL Metal139 AIR-functions");return result;}
  gStage139="pipeline";
  MTLRenderPipelineDescriptor *pd=[MTLRenderPipelineDescriptor new];pd.vertexFunction=vertex;pd.fragmentFunction=fragment;
  pd.colorAttachments[0].pixelFormat=MTLPixelFormatRGBA8Unorm;pd.colorAttachments[0].writeMask=MTLColorWriteMaskAll;
  NSError *error=nil;note139("Metal139 pipeline begin");id<MTLRenderPipelineState> pipeline=[device newRenderPipelineStateWithDescriptor:pd error:&error];
  if(!pipeline||error){note139("FAIL Metal139 pipeline %s",error.localizedDescription.UTF8String?:"nil pipeline");return result;}note139("Metal139 pipeline ok");
  diagnostics139("pipeline");
  gStage139="resources-and-encoding";
  const float positions[12]={-.5f,-.5f,.5f,-.5f,.5f,.5f,-.5f,-.5f,.5f,.5f,-.5f,.5f};
  const float colors[24]={1,0,0,1,1,0,0,1,1,0,0,1,1,0,0,1,1,0,0,1,1,0,0,1};
  uint8_t vertexBytes[4096],colorBytes[4096],readbackBytes[16512];memset(vertexBytes,0x6d,sizeof vertexBytes);memset(colorBytes,0x3b,sizeof colorBytes);memset(readbackBytes,0xa5,sizeof readbackBytes);
  memcpy(vertexBytes+64,positions,sizeof positions);memcpy(colorBytes+64,colors,sizeof colors);
  id<MTLBuffer> vertices=[device newBufferWithBytes:vertexBytes length:sizeof vertexBytes options:MTLResourceStorageModeShared];
  id<MTLBuffer> colours=[device newBufferWithBytes:colorBytes length:sizeof colorBytes options:MTLResourceStorageModeShared];
  id<MTLBuffer> readback=[device newBufferWithBytes:readbackBytes length:sizeof readbackBytes options:MTLResourceStorageModeShared];
  MTLTextureDescriptor *td=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA8Unorm width:64 height:64 mipmapped:NO];td.storageMode=MTLStorageModePrivate;td.usage=MTLTextureUsageRenderTarget;
  id<MTLTexture> texture=[device newTextureWithDescriptor:td];id<MTLCommandQueue> queue=[device newCommandQueue];
  if(!vertices||!colours||!readback||!texture||!queue||vertices.length!=4096||colours.length!=4096||readback.length!=16512||!vertices.contents||!colours.contents||!readback.contents||texture.width!=64||texture.height!=64||texture.pixelFormat!=MTLPixelFormatRGBA8Unorm){note139("FAIL Metal139 resources");return result;}
  id<MTLCommandBuffer> command=[queue commandBuffer];if(!command){note139("FAIL Metal139 command-buffer");return result;}
  MTLRenderPassDescriptor *pass=[MTLRenderPassDescriptor renderPassDescriptor];pass.colorAttachments[0].texture=texture;pass.colorAttachments[0].loadAction=MTLLoadActionClear;pass.colorAttachments[0].storeAction=MTLStoreActionStore;pass.colorAttachments[0].clearColor=MTLClearColorMake(0,0,1,1);
  id<MTLRenderCommandEncoder> encoder=[command renderCommandEncoderWithDescriptor:pass];if(!encoder){note139("FAIL Metal139 render-encoder");return result;}
  [encoder setRenderPipelineState:pipeline];[encoder setVertexBuffer:vertices offset:64 atIndex:0];[encoder setVertexBuffer:colours offset:64 atIndex:1];
  [encoder setViewport:(MTLViewport){0,0,64,64,0,1}];[encoder setScissorRect:(MTLScissorRect){0,0,64,64}];[encoder setCullMode:MTLCullModeNone];[encoder setTriangleFillMode:MTLTriangleFillModeFill];
  [encoder drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:6];[encoder endEncoding];
  id<MTLBlitCommandEncoder> blit=[command blitCommandEncoder];if(!blit){note139("FAIL Metal139 blit-encoder");return result;}
  [blit copyFromTexture:texture sourceSlice:0 sourceLevel:0 sourceOrigin:MTLOriginMake(0,0,0) sourceSize:MTLSizeMake(64,64,1) toBuffer:readback destinationOffset:64 destinationBytesPerRow:256 destinationBytesPerImage:16384];[blit endEncoding];
  dispatch_semaphore_t done=dispatch_semaphore_create(0);if(!done){note139("FAIL Metal139 completion-semaphore");return result;}
  [command addCompletedHandler:^(id<MTLCommandBuffer>){dispatch_semaphore_signal(done);}];
  // Keep explicit owners before commit too: an Objective-C exception after
  // submission must not unwind the last application references to live work.
  gRetained139=[NSMutableArray arrayWithObjects:device,library,vertex,fragment,pipeline,vertices,colours,readback,texture,queue,command,encoder,blit,nil];
  gStage139="commit-and-completion";
  note139("Metal139 commit begin wait-ms=10000");result.committed=true;[command commit];
  long waited=dispatch_semaphore_wait(done,dispatch_time(DISPATCH_TIME_NOW,10000ull*NSEC_PER_MSEC));result.status=command.status;
  note139("Metal139 completion wait=%ld status=%llu",waited,(unsigned long long)result.status);
  if(waited){
   // Keep every object even if the GPU is complete but completion delivery is
   // still pending. The callback owns its semaphore and references no stack.
   gRetained139=[NSMutableArray arrayWithObjects:device,library,vertex,fragment,pipeline,vertices,colours,readback,texture,queue,command,encoder,blit,nil];
   result.retained=true;note139("FAIL Metal139 timeout all-owners-retained=1");return result;
  }
  gRetained139=nil;gStage139="completed-verification";
  if(result.status!=MTLCommandBufferStatusCompleted||command.error||gMissing139){note139("FAIL Metal139 command status=%llu reason=%s",(unsigned long long)result.status,command.error.localizedDescription.UTF8String?:"missing selector or incomplete");return result;}
  auto out=static_cast<const volatile uint8_t *>(readback.contents);auto vp=static_cast<const volatile uint8_t *>(vertices.contents);auto cp=static_cast<const volatile uint8_t *>(colours.contents);
  if(!out||!vp||!cp){note139("FAIL Metal139 completed-views");return result;}
  for(unsigned i=0;i<4096;++i)if(vp[i]!=vertexBytes[i]||cp[i]!=colorBytes[i]){note139("FAIL Metal139 vertex-bytes index=%u",i);return result;}
  for(unsigned i=0;i<64;++i){if(out[i]!=0xa5||out[16448+i]!=0xa5){note139("FAIL Metal139 readback-guard index=%u",i);return result;}result.guards+=2;}
  for(unsigned y=0;y<64;++y)for(unsigned x=0;x<64;++x){bool red=x>=16&&x<48&&y>=16&&y<48;unsigned at=64+4*(64*y+x);
   if(out[at]!=(red?255:0)||out[at+1]!=0||out[at+2]!=(red?0:255)||out[at+3]!=255){note139("FAIL Metal139 pixel=%u,%u actual=%u,%u,%u,%u",x,y,unsigned(out[at]),unsigned(out[at+1]),unsigned(out[at+2]),unsigned(out[at+3]));return result;}++result.pixels;}
  auto surfaceResult=surface139(device,pipeline,vertices,colours,queue);
  if(!surfaceResult.passed){result.retained=surfaceResult.retained;result.status=surfaceResult.status;return result;}
  // Verify the input guards once more after rendering into imported pages.
  for(unsigned i=0;i<4096;++i)if(vp[i]!=vertexBytes[i]||cp[i]!=colorBytes[i]){note139("FAIL IOSurface139 vertex-data-changed index=%u",i);return result;}
  char problem[200]={};uint64_t total=native_bridge_metal_first_problem(problem,sizeof problem);problem[sizeof problem-1]=0;
  unsigned realEvents=gRealEvents139.load(),missing=gMissing139.load();unsigned failure=gtsMetalDiagnosticFailure138(problem,realEvents,missing);
  diagnostics139("verification");
  if(failure){note139("FAIL Metal139 diagnostics mask=%u total=%llu real-events=%u missing=%u text=%s",failure,(unsigned long long)total,realEvents,missing,problem);return result;}
  note139("Metal139 notices total=%llu actionable=0 real-events=0 missing=0",(unsigned long long)total);
  result.passed=true;note139("Metal139 PASS pixels=%u red=1024 blue=3072 guards=%u vertex-bytes=8192 status=4 API=Objective-C desktop=0",result.pixels,result.guards);
 }
 return result;
}

extern "C" GtsMetalResult139 gtsRunMetal139(const void *air,size_t bytes,uint64_t registry,void (*note)(const char *)) {
 @try {return runMetal139(air,bytes,registry,note);}
 @catch(NSException *exception) {
  // Report the real exception. Never turn a failed registration into a pass.
  note139("FAIL Metal139 exception stage=%s name=%s reason=%s",gStage139,exception.name.UTF8String?:"?",exception.reason.UTF8String?:"?");
  GtsMetalResult139 failed={};failed.retained=(gRetained139!=nil);return failed;
 }
}
