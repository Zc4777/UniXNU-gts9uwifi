#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#import <objc/runtime.h>
#include <dispatch/dispatch.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#include <dlfcn.h>
#include "GtsMetalProbe136.h"
#include "NativeBridgeMetalFrontend.h"
static void (*gNote136)(const char *);
static NSMutableArray *gRetained136;
static unsigned gMissing136;
static void note136(const char *format,...) {
 char text[224];va_list args;va_start(args,format);vsnprintf(text,sizeof text,format,args);va_end(args);if(gNote136)gNote136(text);
}
static void missing136(const char *cls,const char *selector){++gMissing136;note136("FAIL Metal136 missing class=%s selector=%s",cls,selector);}
extern "C" GtsMetalResult136 gtsRunMetal136(const void *air,size_t bytes,uint64_t registry,void (*note)(const char *)) {
 GtsMetalResult136 result={};gNote136=note;
 @autoreleasepool {
  note136("Metal136 begin official-frontend=1 API=Objective-C registry=%llu desktop=0",(unsigned long long)registry);
  Class base=objc_getClass("_MTLDevice");size_t size=base?class_getInstanceSize(base):0;
  note136("Metal136 base _MTLDevice=%u instance-bytes=%lu expected=536",unsigned(base!=Nil),(unsigned long)size);
  if(!base||size!=536){note136("FAIL Metal136 device-base-ABI");return result;}
  id<MTLDevice> device=native_bridge_metal_open("/usr/libexec/libvulkan_freedreno.dylib","/private/var/ngpu/cache125",registry,missing136);
  if(!device){note136("FAIL Metal136 device-open");return result;}
  bool conforms=[(id)device conformsToProtocol:@protocol(MTLDevice)];
  Protocol *spi=objc_getProtocol("MTLDeviceSPI");bool privateConforms=spi&&[(id)device conformsToProtocol:spi];
  note136("Metal136 device name=%s protocol=%u SPI=%u max-buffer=%llu",device.name.UTF8String,unsigned(conforms),unsigned(privateConforms),(unsigned long long)device.maxBufferLength);
  if(!conforms||!privateConforms||device.registryID!=registry||device.maxBufferLength<16512){note136("FAIL Metal136 device-queries");return result;}
  void *metal=dlopen("/System/Library/Frameworks/Metal.framework/Metal",RTLD_NOW|RTLD_LOCAL);
  auto add=metal?reinterpret_cast<void (*)(id)>(dlsym(metal,"MTLAddDevice")):nullptr;
  if(!add){note136("FAIL Metal136 MTLAddDevice-export");return result;}
  note136("Metal136 system-registration begin");add(device);
  id<MTLDevice> selected=MTLCreateSystemDefaultDevice();
  if(selected!=device){note136("FAIL Metal136 system-default-device");return result;}
  note136("Metal136 system-registration PASS default-device=official-frontend process-only=1");
  id<MTLLibrary> library=native_bridge_metal_library_with_air(air,bytes);
  id<MTLFunction> vertex=[library newFunctionWithName:@"colored_vertex"],fragment=[library newFunctionWithName:@"colored_fragment"];
  if(!library||!vertex||!fragment||vertex.functionType!=MTLFunctionTypeVertex||fragment.functionType!=MTLFunctionTypeFragment){note136("FAIL Metal136 AIR-functions");return result;}
  MTLRenderPipelineDescriptor *pd=[MTLRenderPipelineDescriptor new];pd.vertexFunction=vertex;pd.fragmentFunction=fragment;
  pd.colorAttachments[0].pixelFormat=MTLPixelFormatRGBA8Unorm;pd.colorAttachments[0].writeMask=MTLColorWriteMaskAll;
  NSError *error=nil;note136("Metal136 pipeline begin");id<MTLRenderPipelineState> pipeline=[device newRenderPipelineStateWithDescriptor:pd error:&error];
  if(!pipeline||error){note136("FAIL Metal136 pipeline %s",error.localizedDescription.UTF8String?:"nil pipeline");return result;}note136("Metal136 pipeline ok");
  const float positions[12]={-.5f,-.5f,.5f,-.5f,.5f,.5f,-.5f,-.5f,.5f,.5f,-.5f,.5f};
  const float colors[24]={1,0,0,1,1,0,0,1,1,0,0,1,1,0,0,1,1,0,0,1,1,0,0,1};
  uint8_t vertexBytes[4096],colorBytes[4096],readbackBytes[16512];memset(vertexBytes,0x6d,sizeof vertexBytes);memset(colorBytes,0x3b,sizeof colorBytes);memset(readbackBytes,0xa5,sizeof readbackBytes);
  memcpy(vertexBytes+64,positions,sizeof positions);memcpy(colorBytes+64,colors,sizeof colors);
  id<MTLBuffer> vertices=[device newBufferWithBytes:vertexBytes length:sizeof vertexBytes options:MTLResourceStorageModeShared];
  id<MTLBuffer> colours=[device newBufferWithBytes:colorBytes length:sizeof colorBytes options:MTLResourceStorageModeShared];
  id<MTLBuffer> readback=[device newBufferWithBytes:readbackBytes length:sizeof readbackBytes options:MTLResourceStorageModeShared];
  MTLTextureDescriptor *td=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA8Unorm width:64 height:64 mipmapped:NO];td.storageMode=MTLStorageModePrivate;td.usage=MTLTextureUsageRenderTarget;
  id<MTLTexture> texture=[device newTextureWithDescriptor:td];id<MTLCommandQueue> queue=[device newCommandQueue];
  if(!vertices||!colours||!readback||!texture||!queue||vertices.length!=4096||colours.length!=4096||readback.length!=16512||!vertices.contents||!colours.contents||!readback.contents||texture.width!=64||texture.height!=64||texture.pixelFormat!=MTLPixelFormatRGBA8Unorm){note136("FAIL Metal136 resources");return result;}
  id<MTLCommandBuffer> command=[queue commandBuffer];if(!command){note136("FAIL Metal136 command-buffer");return result;}
  MTLRenderPassDescriptor *pass=[MTLRenderPassDescriptor renderPassDescriptor];pass.colorAttachments[0].texture=texture;pass.colorAttachments[0].loadAction=MTLLoadActionClear;pass.colorAttachments[0].storeAction=MTLStoreActionStore;pass.colorAttachments[0].clearColor=MTLClearColorMake(0,0,1,1);
  id<MTLRenderCommandEncoder> encoder=[command renderCommandEncoderWithDescriptor:pass];if(!encoder){note136("FAIL Metal136 render-encoder");return result;}
  [encoder setRenderPipelineState:pipeline];[encoder setVertexBuffer:vertices offset:64 atIndex:0];[encoder setVertexBuffer:colours offset:64 atIndex:1];
  [encoder setViewport:(MTLViewport){0,0,64,64,0,1}];[encoder setScissorRect:(MTLScissorRect){0,0,64,64}];[encoder setCullMode:MTLCullModeNone];[encoder setTriangleFillMode:MTLTriangleFillModeFill];
  [encoder drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:6];[encoder endEncoding];
  id<MTLBlitCommandEncoder> blit=[command blitCommandEncoder];if(!blit){note136("FAIL Metal136 blit-encoder");return result;}
  [blit copyFromTexture:texture sourceSlice:0 sourceLevel:0 sourceOrigin:MTLOriginMake(0,0,0) sourceSize:MTLSizeMake(64,64,1) toBuffer:readback destinationOffset:64 destinationBytesPerRow:256 destinationBytesPerImage:16384];[blit endEncoding];
  dispatch_semaphore_t done=dispatch_semaphore_create(0);if(!done){note136("FAIL Metal136 completion-semaphore");return result;}
  [command addCompletedHandler:^(id<MTLCommandBuffer>){dispatch_semaphore_signal(done);}];
  note136("Metal136 commit begin wait-ms=10000");result.committed=true;[command commit];
  long waited=dispatch_semaphore_wait(done,dispatch_time(DISPATCH_TIME_NOW,10000ull*NSEC_PER_MSEC));result.status=command.status;
  note136("Metal136 completion wait=%ld status=%llu",waited,(unsigned long long)result.status);
  if(waited){
   // Keep every object even if the GPU is complete but completion delivery is
   // still pending. The callback owns its semaphore and references no stack.
   gRetained136=[NSMutableArray arrayWithObjects:device,library,vertex,fragment,pipeline,vertices,colours,readback,texture,queue,command,encoder,blit,nil];
   result.retained=true;note136("FAIL Metal136 timeout all-owners-retained=1");return result;
  }
  if(result.status!=MTLCommandBufferStatusCompleted||command.error||gMissing136){note136("FAIL Metal136 command status=%llu reason=%s",(unsigned long long)result.status,command.error.localizedDescription.UTF8String?:"missing selector or incomplete");return result;}
  auto out=static_cast<const volatile uint8_t *>(readback.contents);auto vp=static_cast<const volatile uint8_t *>(vertices.contents);auto cp=static_cast<const volatile uint8_t *>(colours.contents);
  if(!out||!vp||!cp){note136("FAIL Metal136 completed-views");return result;}
  for(unsigned i=0;i<4096;++i)if(vp[i]!=vertexBytes[i]||cp[i]!=colorBytes[i]){note136("FAIL Metal136 vertex-bytes index=%u",i);return result;}
  for(unsigned i=0;i<64;++i){if(out[i]!=0xa5||out[16448+i]!=0xa5){note136("FAIL Metal136 readback-guard index=%u",i);return result;}result.guards+=2;}
  for(unsigned y=0;y<64;++y)for(unsigned x=0;x<64;++x){bool red=x>=16&&x<48&&y>=16&&y<48;unsigned at=64+4*(64*y+x);
   if(out[at]!=(red?255:0)||out[at+1]!=0||out[at+2]!=(red?0:255)||out[at+3]!=255){note136("FAIL Metal136 pixel=%u,%u actual=%u,%u,%u,%u",x,y,unsigned(out[at]),unsigned(out[at+1]),unsigned(out[at+2]),unsigned(out[at+3]));return result;}++result.pixels;}
  char problem[192]={};uint64_t problems=native_bridge_metal_first_problem(problem,sizeof problem);if(problems){note136("FAIL Metal136 problems=%llu %s",(unsigned long long)problems,problem);return result;}
  result.passed=true;note136("Metal136 PASS pixels=%u red=1024 blue=3072 guards=%u vertex-bytes=8192 status=4 API=Objective-C desktop=0",result.pixels,result.guards);
 }
 return result;
}
