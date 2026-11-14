#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#import <objc/runtime.h>
#include <dispatch/dispatch.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#include <dlfcn.h>
#include <atomic>
#include "GtsMetalDiagnostics138.h"
#include "GtsMetalProbe138.h"
#include "NativeBridgeMetalFrontend.h"
static void (*gNote138)(const char *);
static NSMutableArray *gRetained138;
static std::atomic<unsigned> gMissing138,gRealEvents138;
static const char *gStage138="entry";
static void note138(const char *format,...) {
 char text[224];va_list args;va_start(args,format);vsnprintf(text,sizeof text,format,args);va_end(args);if(gNote138)gNote138(text);
}
// Runs under the frontend's problem lock: never call its status/query APIs
// from this hook. Only publish the real text to the board's existing log path.
static void problem138(const char *text){++gRealEvents138;note138("FAIL Metal138 real-problem=%s",text?text:"<null>");}
static void diagnostics138(const char *stage){
 char text[200]={};uint64_t total=native_bridge_metal_first_problem(text,sizeof text);text[sizeof text-1]=0;
 note138("Metal138 diagnostics stage=%s total=%llu real-events=%u missing=%u actionable=%u",stage,(unsigned long long)total,gRealEvents138.load(),gMissing138.load(),unsigned(text[0]!=0));
 if(text[0])note138("Metal138 real-text=%s",text);
}
static void missing138(const char *cls,const char *selector){++gMissing138;note138("FAIL Metal138 missing class=%s selector=%s",cls,selector);}
static GtsMetalResult138 runMetal138(const void *air,size_t bytes,uint64_t registry,void (*note)(const char *)) {
 GtsMetalResult138 result={};gNote138=note;
 native_bridge_metal_problem_hook=problem138;
 @autoreleasepool {
  note138("Metal138 begin official-frontend=1 API=Objective-C registry=%llu desktop=0",(unsigned long long)registry);
  Class base=objc_getClass("_MTLDevice");size_t size=base?class_getInstanceSize(base):0;
  note138("Metal138 base _MTLDevice=%u instance-bytes=%lu expected=536",unsigned(base!=Nil),(unsigned long)size);
  if(!base||size!=536){note138("FAIL Metal138 device-base-ABI");return result;}
  // iPadOS17 MTLAddDevice asserts _deviceArray != NULL before asking the
  // device any protocol or limits. The public default-device query performs
  // the system's dispatch_once setup; nil is valid before our registration.
  gStage138="system-initialize";note138("Metal138 system-initialize begin API=MTLCreateSystemDefaultDevice nil-allowed=1");
  id<MTLDevice> before=MTLCreateSystemDefaultDevice();
  note138("Metal138 system-initialize returned default-present=%u",unsigned(before!=nil));
  gStage138="native-device-open";
  id<MTLDevice> device=native_bridge_metal_open("/usr/libexec/libvulkan_freedreno.dylib","/private/var/ngpu/cache125",registry,missing138);
  if(!device){note138("FAIL Metal138 device-open");return result;}
  diagnostics138("device-open");
  bool conforms=[(id)device conformsToProtocol:@protocol(MTLDevice)];
  Protocol *spi=objc_getProtocol("MTLDeviceSPI");bool privateConforms=spi&&[(id)device conformsToProtocol:spi];
  note138("Metal138 device name=%s protocol=%u SPI=%u max-buffer=%llu",device.name.UTF8String,unsigned(conforms),unsigned(privateConforms),(unsigned long long)device.maxBufferLength);
  if(!conforms||!privateConforms||device.registryID!=registry||device.maxBufferLength<16512){note138("FAIL Metal138 device-queries");return result;}
  void *metal=dlopen("/System/Library/Frameworks/Metal.framework/Metal",RTLD_NOW|RTLD_LOCAL);
  auto add=metal?reinterpret_cast<void (*)(id)>(dlsym(metal,"MTLAddDevice")):nullptr;
  if(!add){note138("FAIL Metal138 MTLAddDevice-export");return result;}
  gStage138="system-registration";note138("Metal138 system-registration begin initialized=1");add(device);
  note138("Metal138 system-registration returned");gStage138="system-default-query";
  id<MTLDevice> selected=MTLCreateSystemDefaultDevice();
  if(selected!=device){note138("FAIL Metal138 system-default-device");return result;}
  note138("Metal138 system-registration PASS default-device=official-frontend process-only=1");
  diagnostics138("registration");
  id<MTLLibrary> library=native_bridge_metal_library_with_air(air,bytes);
  id<MTLFunction> vertex=[library newFunctionWithName:@"colored_vertex"],fragment=[library newFunctionWithName:@"colored_fragment"];
  if(!library||!vertex||!fragment||vertex.functionType!=MTLFunctionTypeVertex||fragment.functionType!=MTLFunctionTypeFragment){note138("FAIL Metal138 AIR-functions");return result;}
  gStage138="pipeline";
  MTLRenderPipelineDescriptor *pd=[MTLRenderPipelineDescriptor new];pd.vertexFunction=vertex;pd.fragmentFunction=fragment;
  pd.colorAttachments[0].pixelFormat=MTLPixelFormatRGBA8Unorm;pd.colorAttachments[0].writeMask=MTLColorWriteMaskAll;
  NSError *error=nil;note138("Metal138 pipeline begin");id<MTLRenderPipelineState> pipeline=[device newRenderPipelineStateWithDescriptor:pd error:&error];
  if(!pipeline||error){note138("FAIL Metal138 pipeline %s",error.localizedDescription.UTF8String?:"nil pipeline");return result;}note138("Metal138 pipeline ok");
  diagnostics138("pipeline");
  gStage138="resources-and-encoding";
  const float positions[12]={-.5f,-.5f,.5f,-.5f,.5f,.5f,-.5f,-.5f,.5f,.5f,-.5f,.5f};
  const float colors[24]={1,0,0,1,1,0,0,1,1,0,0,1,1,0,0,1,1,0,0,1,1,0,0,1};
  uint8_t vertexBytes[4096],colorBytes[4096],readbackBytes[16512];memset(vertexBytes,0x6d,sizeof vertexBytes);memset(colorBytes,0x3b,sizeof colorBytes);memset(readbackBytes,0xa5,sizeof readbackBytes);
  memcpy(vertexBytes+64,positions,sizeof positions);memcpy(colorBytes+64,colors,sizeof colors);
  id<MTLBuffer> vertices=[device newBufferWithBytes:vertexBytes length:sizeof vertexBytes options:MTLResourceStorageModeShared];
  id<MTLBuffer> colours=[device newBufferWithBytes:colorBytes length:sizeof colorBytes options:MTLResourceStorageModeShared];
  id<MTLBuffer> readback=[device newBufferWithBytes:readbackBytes length:sizeof readbackBytes options:MTLResourceStorageModeShared];
  MTLTextureDescriptor *td=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA8Unorm width:64 height:64 mipmapped:NO];td.storageMode=MTLStorageModePrivate;td.usage=MTLTextureUsageRenderTarget;
  id<MTLTexture> texture=[device newTextureWithDescriptor:td];id<MTLCommandQueue> queue=[device newCommandQueue];
  if(!vertices||!colours||!readback||!texture||!queue||vertices.length!=4096||colours.length!=4096||readback.length!=16512||!vertices.contents||!colours.contents||!readback.contents||texture.width!=64||texture.height!=64||texture.pixelFormat!=MTLPixelFormatRGBA8Unorm){note138("FAIL Metal138 resources");return result;}
  id<MTLCommandBuffer> command=[queue commandBuffer];if(!command){note138("FAIL Metal138 command-buffer");return result;}
  MTLRenderPassDescriptor *pass=[MTLRenderPassDescriptor renderPassDescriptor];pass.colorAttachments[0].texture=texture;pass.colorAttachments[0].loadAction=MTLLoadActionClear;pass.colorAttachments[0].storeAction=MTLStoreActionStore;pass.colorAttachments[0].clearColor=MTLClearColorMake(0,0,1,1);
  id<MTLRenderCommandEncoder> encoder=[command renderCommandEncoderWithDescriptor:pass];if(!encoder){note138("FAIL Metal138 render-encoder");return result;}
  [encoder setRenderPipelineState:pipeline];[encoder setVertexBuffer:vertices offset:64 atIndex:0];[encoder setVertexBuffer:colours offset:64 atIndex:1];
  [encoder setViewport:(MTLViewport){0,0,64,64,0,1}];[encoder setScissorRect:(MTLScissorRect){0,0,64,64}];[encoder setCullMode:MTLCullModeNone];[encoder setTriangleFillMode:MTLTriangleFillModeFill];
  [encoder drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:6];[encoder endEncoding];
  id<MTLBlitCommandEncoder> blit=[command blitCommandEncoder];if(!blit){note138("FAIL Metal138 blit-encoder");return result;}
  [blit copyFromTexture:texture sourceSlice:0 sourceLevel:0 sourceOrigin:MTLOriginMake(0,0,0) sourceSize:MTLSizeMake(64,64,1) toBuffer:readback destinationOffset:64 destinationBytesPerRow:256 destinationBytesPerImage:16384];[blit endEncoding];
  dispatch_semaphore_t done=dispatch_semaphore_create(0);if(!done){note138("FAIL Metal138 completion-semaphore");return result;}
  [command addCompletedHandler:^(id<MTLCommandBuffer>){dispatch_semaphore_signal(done);}];
  // Keep explicit owners before commit too: an Objective-C exception after
  // submission must not unwind the last application references to live work.
  gRetained138=[NSMutableArray arrayWithObjects:device,library,vertex,fragment,pipeline,vertices,colours,readback,texture,queue,command,encoder,blit,nil];
  gStage138="commit-and-completion";
  note138("Metal138 commit begin wait-ms=10000");result.committed=true;[command commit];
  long waited=dispatch_semaphore_wait(done,dispatch_time(DISPATCH_TIME_NOW,10000ull*NSEC_PER_MSEC));result.status=command.status;
  note138("Metal138 completion wait=%ld status=%llu",waited,(unsigned long long)result.status);
  if(waited){
   // Keep every object even if the GPU is complete but completion delivery is
   // still pending. The callback owns its semaphore and references no stack.
   gRetained138=[NSMutableArray arrayWithObjects:device,library,vertex,fragment,pipeline,vertices,colours,readback,texture,queue,command,encoder,blit,nil];
   result.retained=true;note138("FAIL Metal138 timeout all-owners-retained=1");return result;
  }
  gRetained138=nil;gStage138="completed-verification";
  if(result.status!=MTLCommandBufferStatusCompleted||command.error||gMissing138){note138("FAIL Metal138 command status=%llu reason=%s",(unsigned long long)result.status,command.error.localizedDescription.UTF8String?:"missing selector or incomplete");return result;}
  auto out=static_cast<const volatile uint8_t *>(readback.contents);auto vp=static_cast<const volatile uint8_t *>(vertices.contents);auto cp=static_cast<const volatile uint8_t *>(colours.contents);
  if(!out||!vp||!cp){note138("FAIL Metal138 completed-views");return result;}
  for(unsigned i=0;i<4096;++i)if(vp[i]!=vertexBytes[i]||cp[i]!=colorBytes[i]){note138("FAIL Metal138 vertex-bytes index=%u",i);return result;}
  for(unsigned i=0;i<64;++i){if(out[i]!=0xa5||out[16448+i]!=0xa5){note138("FAIL Metal138 readback-guard index=%u",i);return result;}result.guards+=2;}
  for(unsigned y=0;y<64;++y)for(unsigned x=0;x<64;++x){bool red=x>=16&&x<48&&y>=16&&y<48;unsigned at=64+4*(64*y+x);
   if(out[at]!=(red?255:0)||out[at+1]!=0||out[at+2]!=(red?0:255)||out[at+3]!=255){note138("FAIL Metal138 pixel=%u,%u actual=%u,%u,%u,%u",x,y,unsigned(out[at]),unsigned(out[at+1]),unsigned(out[at+2]),unsigned(out[at+3]));return result;}++result.pixels;}
  char problem[200]={};uint64_t total=native_bridge_metal_first_problem(problem,sizeof problem);problem[sizeof problem-1]=0;
  unsigned realEvents=gRealEvents138.load(),missing=gMissing138.load();unsigned failure=gtsMetalDiagnosticFailure138(problem,realEvents,missing);
  diagnostics138("verification");
  if(failure){note138("FAIL Metal138 diagnostics mask=%u total=%llu real-events=%u missing=%u text=%s",failure,(unsigned long long)total,realEvents,missing,problem);return result;}
  note138("Metal138 notices total=%llu actionable=0 real-events=0 missing=0",(unsigned long long)total);
  result.passed=true;note138("Metal138 PASS pixels=%u red=1024 blue=3072 guards=%u vertex-bytes=8192 status=4 API=Objective-C desktop=0",result.pixels,result.guards);
 }
 return result;
}

extern "C" GtsMetalResult138 gtsRunMetal138(const void *air,size_t bytes,uint64_t registry,void (*note)(const char *)) {
 @try {return runMetal138(air,bytes,registry,note);}
 @catch(NSException *exception) {
  // Report the real exception. Never turn a failed registration into a pass.
  note138("FAIL Metal138 exception stage=%s name=%s reason=%s",gStage138,exception.name.UTF8String?:"?",exception.reason.UTF8String?:"?");
  GtsMetalResult138 failed={};failed.retained=(gRetained138!=nil);return failed;
 }
}
