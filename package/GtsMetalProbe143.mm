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
#include "GtsMetalProbe143.h"
#include "NativeBridgeMetalFrontend.h"
#include "GtsGopMode142.h"
#include "GtsScanoutLimits143.h"
#include <unistd.h>
static void (*gNote143)(const char *);
static NSMutableArray *gRetained143;
static std::atomic<unsigned> gMissing143,gRealEvents143;
static const char *gStage143="entry";
static void note143(const char *format,...) {
 char text[224];va_list args;va_start(args,format);vsnprintf(text,sizeof text,format,args);va_end(args);if(gNote143)gNote143(text);
}
// Runs under the frontend's problem lock: never call its status/query APIs
// from this hook. Only publish the real text to the board's existing log path.
static void problem143(const char *text){++gRealEvents143;note143("FAIL Metal143 real-problem=%s",text?text:"<null>");}
static void diagnostics143(const char *stage){
 char text[200]={};uint64_t total=native_bridge_metal_first_problem(text,sizeof text);text[sizeof text-1]=0;
 note143("Metal143 diagnostics stage=%s total=%llu real-events=%u missing=%u actionable=%u",stage,(unsigned long long)total,gRealEvents143.load(),gMissing143.load(),unsigned(text[0]!=0));
 if(text[0])note143("Metal143 real-text=%s",text);
}
static void missing143(const char *cls,const char *selector){++gMissing143;note143("FAIL Metal143 missing class=%s selector=%s",cls,selector);}
static bool surfaceService143() {
 void *library=dlopen("/System/Library/Frameworks/IOKit.framework/IOKit",RTLD_NOW|RTLD_LOCAL);
 auto match=library?reinterpret_cast<decltype(&IOServiceMatching)>(dlsym(library,"IOServiceMatching")):nullptr;
 auto lookup=library?reinterpret_cast<decltype(&IOServiceGetMatchingService)>(dlsym(library,"IOServiceGetMatchingService")):nullptr;
 auto open=library?reinterpret_cast<decltype(&IOServiceOpen)>(dlsym(library,"IOServiceOpen")):nullptr;
 auto close=library?reinterpret_cast<decltype(&IOServiceClose)>(dlsym(library,"IOServiceClose")):nullptr;
 auto release=library?reinterpret_cast<decltype(&IOObjectRelease)>(dlsym(library,"IOObjectRelease")):nullptr;
 if(!match||!lookup||!open||!close||!release){note143("FAIL IOSurface143 service-exports");return false;}
 io_service_t service=lookup(MACH_PORT_NULL,match("IOSurfaceRoot"));
 if(!service){note143("FAIL IOSurface143 service-not-found class=IOSurfaceRoot");return false;}
 io_connect_t connection=0;kern_return_t status=open(service,mach_task_self(),0,&connection);
 release(service);
 note143("IOSurface143 service-open status=%x connection=%u expected-client=IOSurfaceRootUserClient",unsigned(status),unsigned(connection!=0));
 if(status||!connection){if(connection)close(connection);return false;}
 kern_return_t closed=close(connection);note143("IOSurface143 service-close status=%x",unsigned(closed));
 return !closed;
}

static void presentInfo143() {
 void *library=dlopen("/System/Library/Frameworks/IOKit.framework/IOKit",RTLD_NOW|RTLD_LOCAL);
 auto match=library?reinterpret_cast<decltype(&IOServiceMatching)>(dlsym(library,"IOServiceMatching")):nullptr;
 auto lookup=library?reinterpret_cast<decltype(&IOServiceGetMatchingService)>(dlsym(library,"IOServiceGetMatchingService")):nullptr;
 auto release=library?reinterpret_cast<decltype(&IOObjectRelease)>(dlsym(library,"IOObjectRelease")):nullptr;
 auto property=library?reinterpret_cast<decltype(&IORegistryEntryCreateCFProperty)>(dlsym(library,"IORegistryEntryCreateCFProperty")):nullptr;
 if(!match||!lookup||!release||!property){note143("Present143 readiness-query unavailable");return;}
 io_service_t presenter=lookup(MACH_PORT_NULL,match("NativeGOPPresenter"));bool registered=presenter!=0;if(presenter)release(presenter);
 io_service_t accelerator=lookup(MACH_PORT_NULL,match("NativeAdrenoGpuPublished"));char plugin[96]={};
 if(accelerator){CFTypeRef value=property(accelerator,CFSTR("MetalPluginName"),kCFAllocatorDefault,0);release(accelerator);
  if(value){if(CFGetTypeID(value)==CFStringGetTypeID())(void)CFStringGetCString((CFStringRef)value,plugin,sizeof plugin,kCFStringEncodingUTF8);CFRelease(value);}}
 note143("Present143 readiness presenter-service=%u accelerator=%u plugin=%s test-scanout-writes=0",unsigned(registered),unsigned(accelerator!=0),plugin[0]?plugin:"<none>");
}

struct GtsScreenResult143 {bool passed,retained;uint64_t status;};
static io_connect_t gScreenConnection143;static mach_vm_address_t gScreenAddress143;static mach_vm_size_t gScreenBytes143;
static GtsScreenResult143 screen143(id<MTLDevice> device,id<MTLCommandQueue> queue,uint64_t registry) {
 GtsScreenResult143 result={};gStage143="scanout-open";
 void *iokit=dlopen("/System/Library/Frameworks/IOKit.framework/IOKit",RTLD_NOW|RTLD_LOCAL);
#define SCREEN143(name) auto name=iokit?reinterpret_cast<decltype(&IO##name)>(dlsym(iokit,"IO" #name)):nullptr
 SCREEN143(ServiceMatching);SCREEN143(ServiceGetMatchingService);SCREEN143(RegistryEntryGetRegistryEntryID);SCREEN143(ServiceOpen);SCREEN143(ServiceClose);SCREEN143(ObjectRelease);SCREEN143(ConnectCallStructMethod);SCREEN143(ConnectMapMemory64);SCREEN143(ConnectUnmapMemory64);
#undef SCREEN143
 if(!ServiceMatching||!ServiceGetMatchingService||!RegistryEntryGetRegistryEntryID||!ServiceOpen||!ServiceClose||!ObjectRelease||!ConnectCallStructMethod||!ConnectMapMemory64||!ConnectUnmapMemory64){note143("FAIL Screen143 exports");return result;}
 struct Mapping {io_connect_t port=0;mach_vm_address_t address=0;bool keep=false;decltype(ServiceClose) close;decltype(ConnectUnmapMemory64) unmap;
  ~Mapping(){if(keep)return;if(address){kern_return_t s=unmap(port,0x5343,mach_task_self(),address);note143("Screen143 cleanup-unmap status=%x",s);}if(port){kern_return_t s=close(port);note143("Screen143 cleanup-close status=%x",s);}}
 } mapping{0,0,false,ServiceClose,ConnectUnmapMemory64};
 io_service_t service=ServiceGetMatchingService(MACH_PORT_NULL,ServiceMatching("NativeAdrenoGpuPublished"));uint64_t found=0;
 kern_return_t status=service?RegistryEntryGetRegistryEntryID(service,&found):kIOReturnNotFound;
 if(status||found!=registry){if(service)ObjectRelease(service);note143("FAIL Screen143 accelerator-identity status=%x",status);return result;}
 status=ServiceOpen(service,mach_task_self(),0x4148,&mapping.port);ObjectRelease(service);
 note143("Screen143 map-client status=%x connection=%u GPU-VM=0",status,unsigned(mapping.port!=0));if(status||!mapping.port)return result;
 uint32_t probe[2]={0x4e544e4c,~0u};int selector=-1;
 for(unsigned i=0;i<256;++i){size_t n=0;if(!ConnectCallStructMethod(mapping.port,i,probe,sizeof probe,nullptr,&n)){selector=int(i);break;}}
 NGPMode mode={};uint32_t request[2]={0x4e544e4c,0x7000};size_t bytes=sizeof mode;
 status=selector<0?kIOReturnUnsupported:ConnectCallStructMethod(mapping.port,unsigned(selector),request,sizeof request,&mode,&bytes);
 if(status||bytes!=sizeof mode||!gtsModeValid142(mode)||!gtsScanoutGeometry143(mode.width,mode.height,mode.stride,mode.bytes)){note143("FAIL Screen143 mode status=%x bytes=%lu",status,(unsigned long)bytes);return result;}
 mach_vm_size_t mappedBytes=0;status=ConnectMapMemory64(mapping.port,0x5343,mach_task_self(),&mapping.address,&mappedBytes,kIOMapAnywhere);
 note143("Screen143 map status=%x aligned=%u bytes=%llu rows=%u width=%llu stride=%llu",status,unsigned(mapping.address&&!(mapping.address&4095)),(unsigned long long)mappedBytes,GtsScanoutRows143,(unsigned long long)mode.width,(unsigned long long)mode.stride);
 if(status||!mapping.address||(mapping.address&4095)||mappedBytes!=GtsScanoutMappingBytes143)return result;
 auto view=reinterpret_cast<const volatile uint8_t *>(mapping.address);const size_t patchBytes=size_t(mode.stride)*GtsScanoutRows143;
 bool good=true;
 @autoreleasepool {
  id<MTLBuffer> target=[device newBufferWithBytesNoCopy:reinterpret_cast<void *>(mapping.address) length:GtsScanoutMappingBytes143 options:MTLResourceStorageModeShared deallocator:nil];
  id<MTLBuffer> backup=[device newBufferWithLength:GtsScanoutMappingBytes143 options:MTLResourceStorageModeShared];
  if(!target||!backup||!backup.contents){note143("FAIL Screen143 buffer-import");return result;}
  auto saved=static_cast<uint8_t *>(backup.contents);for(size_t i=0;i<GtsScanoutMappingBytes143;++i)saved[i]=view[i];
  auto descriptor=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatBGRA8Unorm width:mode.width height:GtsScanoutRows143 mipmapped:NO];descriptor.storageMode=MTLStorageModePrivate;descriptor.usage=MTLTextureUsageRenderTarget|MTLTextureUsageShaderRead;
  id<MTLTexture> patch=[device newTextureWithDescriptor:descriptor];if(!patch){note143("FAIL Screen143 patch-texture");return result;}
  auto wait=[&](id<MTLCommandBuffer> command,const char *stage)->bool {
   dispatch_semaphore_t done=dispatch_semaphore_create(0);if(!command||!done){note143("FAIL Screen143 command stage=%s",stage);return false;}
   [command addCompletedHandler:^(id<MTLCommandBuffer>){dispatch_semaphore_signal(done);}];
   gRetained143=[NSMutableArray arrayWithObjects:device,queue,target,backup,patch,command,nil];gScreenConnection143=mapping.port;gScreenAddress143=mapping.address;gScreenBytes143=mappedBytes;
   note143("Screen143 commit stage=%s timeout-ms=10000",stage);[command commit];long waited=dispatch_semaphore_wait(done,dispatch_time(DISPATCH_TIME_NOW,10000ull*NSEC_PER_MSEC));result.status=command.status;
   note143("Screen143 completion stage=%s wait=%ld status=%llu",stage,waited,(unsigned long long)result.status);
   if(waited){mapping.keep=true;result.retained=true;note143("FAIL Screen143 timeout mapping-and-owners-retained=1");return false;}
   gRetained143=nil;gScreenConnection143=0;gScreenAddress143=0;gScreenBytes143=0;
   if(result.status!=MTLCommandBufferStatusCompleted||command.error){note143("FAIL Screen143 command stage=%s",stage);return false;}return true;
  };
  gStage143="scanout-clear";
  {
   id<MTLCommandBuffer> command=[queue commandBuffer];auto pass=[MTLRenderPassDescriptor renderPassDescriptor];pass.colorAttachments[0].texture=patch;pass.colorAttachments[0].loadAction=MTLLoadActionClear;pass.colorAttachments[0].storeAction=MTLStoreActionStore;pass.colorAttachments[0].clearColor=MTLClearColorMake(0,1,0,1);
   id<MTLRenderCommandEncoder> encoder=[command renderCommandEncoderWithDescriptor:pass];if(!encoder){note143("FAIL Screen143 clear-encoder");return result;}[encoder endEncoding];if(!wait(command,"clear"))return result;
  }
  gStage143="scanout-write";
  {
   id<MTLCommandBuffer> command=[queue commandBuffer];id<MTLBlitCommandEncoder> blit=[command blitCommandEncoder];if(!blit){note143("FAIL Screen143 write-encoder");return result;}
   [blit copyFromTexture:patch sourceSlice:0 sourceLevel:0 sourceOrigin:MTLOriginMake(0,0,0) sourceSize:MTLSizeMake(mode.width,GtsScanoutRows143,1) toBuffer:target destinationOffset:0 destinationBytesPerRow:mode.stride destinationBytesPerImage:patchBytes];[blit endEncoding];if(!wait(command,"write"))return result;
  }
  size_t pixels=0,guards=0;good=gtsScanoutGreen143(view,saved,mode.width,mode.stride,GtsScanoutMappingBytes143,&pixels,&guards);
  note143("Screen143 write-verify valid=%u pixels=%lu guards=%lu hold-ms=750",unsigned(good),(unsigned long)pixels,(unsigned long)guards);if(good)usleep(750000);
  gStage143="scanout-restore";
  {
   id<MTLCommandBuffer> command=[queue commandBuffer];id<MTLBlitCommandEncoder> blit=[command blitCommandEncoder];if(!blit){note143("FAIL Screen143 restore-encoder");return result;}
   [blit copyFromBuffer:backup sourceOffset:0 toBuffer:target destinationOffset:0 size:patchBytes];[blit endEncoding];if(!wait(command,"restore"))return result;
  }
  if(!gtsScanoutRestored143(view,saved,GtsScanoutMappingBytes143)){good=false;note143("FAIL Screen143 restore-verify external-display-write-possible=1");}
 }
 status=ConnectUnmapMemory64(mapping.port,0x5343,mach_task_self(),mapping.address);if(status){note143("FAIL Screen143 unmap status=%x",status);return result;}mapping.address=0;
 status=ServiceClose(mapping.port);mapping.port=0;if(status){note143("FAIL Screen143 close status=%x",status);return result;}
 if(!good){note143("FAIL Screen143 pixels-or-guards");return result;}
 result.passed=true;note143("Screen143 PASS rows=%u pixels=%llu restored-bytes=%u real-scanout=1 GPU-copy=1 desktop=0",GtsScanoutRows143,(unsigned long long)(mode.width*GtsScanoutRows143),GtsScanoutMappingBytes143);return result;
}

struct GtsCompositeResult143 {bool passed,retained;unsigned pixels,padding;uint64_t status;};
static IOSurfaceRef gCompositeRetained143,gCompositeSourceRetained143;
static GtsCompositeResult143 composite143(id<MTLDevice> device,id<MTLLibrary> library,id<MTLTexture> layer,IOSurfaceRef source,id<MTLBuffer> colours,id<MTLCommandQueue> queue) {
 GtsCompositeResult143 result={};gStage143="composition-prepare";
 size_t sourceBytes=IOSurfaceGetAllocSize(source);uint8_t sourceBefore[65536];
 if(!sourceBytes||sourceBytes>sizeof sourceBefore||IOSurfaceLock(source,kIOSurfaceLockReadOnly,nullptr)){note143("FAIL Composite143 source-snapshot-lock");return result;}
 void *sourceBase=IOSurfaceGetBaseAddress(source);if(sourceBase)memcpy(sourceBefore,sourceBase,sourceBytes);
 kern_return_t sourceUnlock=IOSurfaceUnlock(source,kIOSurfaceLockReadOnly,nullptr);if(!sourceBase||sourceUnlock){note143("FAIL Composite143 source-snapshot-unlock");return result;}
 IOSurfaceRef destination=IOSurfaceCreate((__bridge CFDictionaryRef)@{(id)kIOSurfaceWidth:@64,(id)kIOSurfaceHeight:@64,(id)kIOSurfaceBytesPerElement:@4,(id)kIOSurfaceBytesPerRow:@384,(id)kIOSurfacePixelFormat:@((uint32_t)0x52474241)});
 if(!destination){note143("FAIL Composite143 destination-create");return result;}
 struct Owner {IOSurfaceRef value;~Owner(){if(value)CFRelease(value);}} owner{destination};
 size_t row=IOSurfaceGetBytesPerRow(destination),allocation=IOSurfaceGetAllocSize(destination);void *base=IOSurfaceGetBaseAddress(destination);
 note143("Composite143 layout row=%lu allocation=%lu source-bytes=%lu",(unsigned long)row,(unsigned long)allocation,(unsigned long)sourceBytes);
 if(!base||((uintptr_t)base&4095)||row!=384||allocation<row*64||allocation>65536||(allocation&4095)||IOSurfaceGetWidth(destination)!=64||IOSurfaceGetHeight(destination)!=64||IOSurfaceGetPixelFormat(destination)!=0x52474241){note143("FAIL Composite143 layout");return result;}
 if(IOSurfaceLock(destination,0,nullptr)){note143("FAIL Composite143 destination-init-lock");return result;}memset(base,0xa5,allocation);
 if(IOSurfaceUnlock(destination,0,nullptr)){note143("FAIL Composite143 destination-init-unlock");return result;}
 auto descriptor=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA8Unorm width:64 height:64 mipmapped:NO];descriptor.storageMode=MTLStorageModeShared;descriptor.usage=MTLTextureUsageRenderTarget|MTLTextureUsageShaderRead;
 id<MTLTexture> target=[device newTextureWithDescriptor:descriptor iosurface:destination plane:0];
 if(!target||target.iosurface!=destination){note143("FAIL Composite143 destination-import");return result;}
 MTLRenderPipelineDescriptor *pd=[MTLRenderPipelineDescriptor new];pd.vertexFunction=[library newFunctionWithName:@"colored_vertex"];pd.fragmentFunction=[library newFunctionWithName:@"sampled_fragment"];pd.colorAttachments[0].pixelFormat=MTLPixelFormatRGBA8Unorm;
 NSError *error=nil;note143("Composite143 sampled-pipeline begin");id<MTLRenderPipelineState> pipeline=[device newRenderPipelineStateWithDescriptor:pd error:&error];
 if(!pipeline||error){note143("FAIL Composite143 sampled-pipeline %s",error.localizedDescription.UTF8String?:"nil");return result;}
 id<MTLCommandBuffer> command=[queue commandBuffer];if(!command){note143("FAIL Composite143 command");return result;}
 auto pass=[MTLRenderPassDescriptor renderPassDescriptor];pass.colorAttachments[0].texture=target;pass.colorAttachments[0].loadAction=MTLLoadActionClear;pass.colorAttachments[0].storeAction=MTLStoreActionStore;pass.colorAttachments[0].clearColor=MTLClearColorMake(0,1,0,1);
 id<MTLRenderCommandEncoder> encoder=[command renderCommandEncoderWithDescriptor:pass];if(!encoder){note143("FAIL Composite143 encoder");return result;}
 const float positions[12]={-1,-1,1,-1,1,1,-1,-1,1,1,-1,1};
 [encoder setRenderPipelineState:pipeline];[encoder setVertexBytes:positions length:sizeof positions atIndex:0];[encoder setVertexBuffer:colours offset:64 atIndex:1];[encoder setFragmentTexture:layer atIndex:0];
 // The original AIR samples normalized position.xy/8; this viewport reads the
 // whole64x64 source into the top-left8x8 corner, leaving green clear outside.
 [encoder setViewport:(MTLViewport){0,0,8,8,0,1}];[encoder setScissorRect:(MTLScissorRect){0,0,64,64}];[encoder setCullMode:MTLCullModeNone];[encoder drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:6];[encoder endEncoding];
 dispatch_semaphore_t done=dispatch_semaphore_create(0);if(!done){note143("FAIL Composite143 semaphore");return result;}
 [command addCompletedHandler:^(id<MTLCommandBuffer>){dispatch_semaphore_signal(done);}];
 gRetained143=[NSMutableArray arrayWithObjects:device,library,layer,colours,target,pipeline,queue,command,encoder,nil];gCompositeRetained143=(IOSurfaceRef)CFRetain(destination);gCompositeSourceRetained143=(IOSurfaceRef)CFRetain(source);gStage143="composition-submit";
 note143("Composite143 commit begin sample=64x64-to-8x8 destination=64x64 clear=green timeout-ms=10000");[command commit];
 long waited=dispatch_semaphore_wait(done,dispatch_time(DISPATCH_TIME_NOW,10000ull*NSEC_PER_MSEC));result.status=command.status;note143("Composite143 completion wait=%ld status=%llu",waited,(unsigned long long)result.status);
 if(waited){result.retained=true;note143("FAIL Composite143 timeout both-surfaces-retained=1");return result;}
 gRetained143=nil;CFRelease(gCompositeRetained143);gCompositeRetained143=nullptr;CFRelease(gCompositeSourceRetained143);gCompositeSourceRetained143=nullptr;
 if(result.status!=MTLCommandBufferStatusCompleted||command.error){note143("FAIL Composite143 command %s",command.error.localizedDescription.UTF8String?:"incomplete");return result;}
 gStage143="composition-verify";
 if(IOSurfaceLock(destination,kIOSurfaceLockReadOnly,nullptr)){note143("FAIL Composite143 destination-read-lock");return result;}
 struct Unlock {IOSurfaceRef value;~Unlock(){if(value)(void)IOSurfaceUnlock(value,kIOSurfaceLockReadOnly,nullptr);}} unlock{destination};
 auto out=static_cast<const volatile uint8_t *>(IOSurfaceGetBaseAddress(destination));if(!out||IOSurfaceGetBytesPerRow(destination)!=row||IOSurfaceGetAllocSize(destination)!=allocation){note143("FAIL Composite143 completed-layout");return result;}
 for(unsigned y=0;y<64;++y)for(unsigned x=0;x<64;++x){bool sampled=x<8&&y<8,red=sampled&&x>=2&&x<6&&y>=2&&y<6;size_t at=row*y+4*x;
  if(out[at]!=(red?255:0)||out[at+1]!=(sampled?0:255)||out[at+2]!=((sampled&&!red)?255:0)||out[at+3]!=255){note143("FAIL Composite143 pixel=%u,%u actual=%u,%u,%u,%u",x,y,unsigned(out[at]),unsigned(out[at+1]),unsigned(out[at+2]),unsigned(out[at+3]));return result;}++result.pixels;}
 for(size_t at=0;at<allocation;++at)if(at>=row*64||at%row>=256){if(out[at]!=0xa5){note143("FAIL Composite143 padding-offset=%lu",(unsigned long)at);return result;}++result.padding;}
 if(IOSurfaceUnlock(destination,kIOSurfaceLockReadOnly,nullptr)){unlock.value=nullptr;note143("FAIL Composite143 destination-read-unlock");return result;}unlock.value=nullptr;
 if(IOSurfaceLock(source,kIOSurfaceLockReadOnly,nullptr)){note143("FAIL Composite143 source-read-lock");return result;}Unlock sourceLock{source};
 auto actual=static_cast<const volatile uint8_t *>(IOSurfaceGetBaseAddress(source));if(!actual||IOSurfaceGetAllocSize(source)!=sourceBytes){note143("FAIL Composite143 source-layout");return result;}
 for(size_t at=0;at<sourceBytes;++at)if(actual[at]!=sourceBefore[at]){note143("FAIL Composite143 source-modified offset=%lu",(unsigned long)at);return result;}
 if(IOSurfaceUnlock(source,kIOSurfaceLockReadOnly,nullptr)){sourceLock.value=nullptr;note143("FAIL Composite143 source-read-unlock");return result;}sourceLock.value=nullptr;
 result.passed=true;note143("Composite143 PASS pixels=%u sampled=64 red=16 blue=48 green=4032 padding=%u source-bytes=%lu source-unchanged=1",result.pixels,result.padding,(unsigned long)sourceBytes);return result;
}

struct GtsSurfaceResult143 {bool passed,retained;unsigned pixels,padding;uint64_t status;};
static IOSurfaceRef gSurfaceRetained143;
static GtsSurfaceResult143 surface143(id<MTLDevice> device,id<MTLLibrary> library,id<MTLRenderPipelineState> pipeline,id<MTLBuffer> vertices,id<MTLBuffer> colours,id<MTLCommandQueue> queue) {
 GtsSurfaceResult143 result={};gStage143="IOSurface-service-open";
 if(!surfaceService143())return result;
 gStage143="IOSurface-create";
 note143("IOSurface143 create begin width=64 height=64 row=320 bytes-per-element=4 format=RGBA explicit-service-grant=1");
 IOSurfaceRef surface=IOSurfaceCreate((__bridge CFDictionaryRef)@{
  (id)kIOSurfaceWidth:@64,(id)kIOSurfaceHeight:@64,(id)kIOSurfaceBytesPerElement:@4,
  (id)kIOSurfaceBytesPerRow:@320,(id)kIOSurfacePixelFormat:@((uint32_t)0x52474241)});
 if(!surface){note143("FAIL IOSurface143 create");return result;}
 struct Owner {IOSurfaceRef value;~Owner(){if(value)CFRelease(value);}} owner{surface};
 size_t row=IOSurfaceGetBytesPerRow(surface),allocation=IOSurfaceGetAllocSize(surface);void *base=IOSurfaceGetBaseAddress(surface);
 note143("IOSurface143 layout width=%lu height=%lu row=%lu alloc=%lu page-aligned=%u",(unsigned long)IOSurfaceGetWidth(surface),(unsigned long)IOSurfaceGetHeight(surface),(unsigned long)row,(unsigned long)allocation,unsigned(base&&!((uintptr_t)base&4095)));
 if(IOSurfaceGetWidth(surface)!=64||IOSurfaceGetHeight(surface)!=64||IOSurfaceGetBytesPerElement(surface)!=4||IOSurfaceGetPixelFormat(surface)!=0x52474241||row!=320||allocation<row*64||allocation>65536||(allocation&4095)||!base||((uintptr_t)base&4095)){note143("FAIL IOSurface143 layout");return result;}
 if(IOSurfaceLock(surface,0,nullptr)){note143("FAIL IOSurface143 initial-lock");return result;}
 memset(base,0xa5,allocation);
 if(IOSurfaceUnlock(surface,0,nullptr)){note143("FAIL IOSurface143 initial-unlock");return result;}
 gStage143="IOSurface-import";
 auto descriptor=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA8Unorm width:64 height:64 mipmapped:NO];descriptor.storageMode=MTLStorageModeShared;descriptor.usage=MTLTextureUsageRenderTarget|MTLTextureUsageShaderRead;
 id<MTLTexture> texture=[device newTextureWithDescriptor:descriptor iosurface:surface plane:0];
 if(!texture||texture.iosurface!=surface||texture.width!=64||texture.height!=64||texture.pixelFormat!=MTLPixelFormatRGBA8Unorm){note143("FAIL IOSurface143 import-texture");return result;}
 note143("IOSurface143 import-texture ok real-surface=1 shared=1");
 id<MTLCommandBuffer> command=[queue commandBuffer];if(!command){note143("FAIL IOSurface143 command");return result;}
 auto pass=[MTLRenderPassDescriptor renderPassDescriptor];pass.colorAttachments[0].texture=texture;pass.colorAttachments[0].loadAction=MTLLoadActionClear;pass.colorAttachments[0].storeAction=MTLStoreActionStore;pass.colorAttachments[0].clearColor=MTLClearColorMake(0,0,1,1);
 id<MTLRenderCommandEncoder> encoder=[command renderCommandEncoderWithDescriptor:pass];if(!encoder){note143("FAIL IOSurface143 encoder");return result;}
 [encoder setRenderPipelineState:pipeline];[encoder setVertexBuffer:vertices offset:64 atIndex:0];[encoder setVertexBuffer:colours offset:64 atIndex:1];
 [encoder setViewport:(MTLViewport){0,0,64,64,0,1}];[encoder setScissorRect:(MTLScissorRect){0,0,64,64}];[encoder setCullMode:MTLCullModeNone];[encoder setTriangleFillMode:MTLTriangleFillModeFill];
 [encoder drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:6];[encoder endEncoding];
 dispatch_semaphore_t done=dispatch_semaphore_create(0);if(!done){note143("FAIL IOSurface143 semaphore");return result;}
 [command addCompletedHandler:^(id<MTLCommandBuffer>){dispatch_semaphore_signal(done);}];
 // The frontend's imported buffer owns a surface reference too. Keep an
 // explicit one until the completion handler is delivered, including timeout.
 gRetained143=[NSMutableArray arrayWithObjects:device,pipeline,vertices,colours,texture,queue,command,encoder,nil];
 gSurfaceRetained143=(IOSurfaceRef)CFRetain(surface);gStage143="IOSurface-commit-completion";
 note143("IOSurface143 commit begin timeout-ms=10000 direct-target=1");[command commit];
 long waited=dispatch_semaphore_wait(done,dispatch_time(DISPATCH_TIME_NOW,10000ull*NSEC_PER_MSEC));result.status=command.status;
 note143("IOSurface143 completion wait=%ld status=%llu",waited,(unsigned long long)result.status);
 if(waited){result.retained=true;note143("FAIL IOSurface143 timeout all-owners-retained=1");return result;}
 gRetained143=nil;CFRelease(gSurfaceRetained143);gSurfaceRetained143=nullptr;
 if(result.status!=MTLCommandBufferStatusCompleted||command.error){note143("FAIL IOSurface143 command-error %s",command.error.localizedDescription.UTF8String?:"incomplete");return result;}
 gStage143="IOSurface-CPU-verification";
 if(IOSurfaceLock(surface,kIOSurfaceLockReadOnly,nullptr)){note143("FAIL IOSurface143 read-lock");return result;}
 struct Unlock {IOSurfaceRef value;~Unlock(){if(value)(void)IOSurfaceUnlock(value,kIOSurfaceLockReadOnly,nullptr);}} unlock{surface};
 auto out=static_cast<const volatile uint8_t *>(IOSurfaceGetBaseAddress(surface));
 if(!out||IOSurfaceGetBytesPerRow(surface)!=row||IOSurfaceGetAllocSize(surface)!=allocation){note143("FAIL IOSurface143 completed-layout");return result;}
 for(unsigned y=0;y<64;++y)for(unsigned x=0;x<64;++x){bool red=x>=16&&x<48&&y>=16&&y<48;size_t at=row*y+4*x;
  if(out[at]!=(red?255:0)||out[at+1]!=0||out[at+2]!=(red?0:255)||out[at+3]!=255){note143("FAIL IOSurface143 pixel=%u,%u actual=%u,%u,%u,%u",x,y,unsigned(out[at]),unsigned(out[at+1]),unsigned(out[at+2]),unsigned(out[at+3]));return result;}++result.pixels;}
 for(size_t at=0;at<allocation;++at)if(at>=row*64||at%row>=256){if(out[at]!=0xa5){note143("FAIL IOSurface143 padding-offset=%lu actual=%u",(unsigned long)at,unsigned(out[at]));return result;}++result.padding;}
 if(IOSurfaceUnlock(surface,kIOSurfaceLockReadOnly,nullptr)){unlock.value=nullptr;note143("FAIL IOSurface143 read-unlock");return result;}unlock.value=nullptr;
 result.passed=true;note143("IOSurface143 PASS pixels=%u row-padding=%u row=%lu allocation=%lu direct-render=1 status=4",result.pixels,result.padding,(unsigned long)row,(unsigned long)allocation);
 auto composed=composite143(device,library,texture,surface,colours,queue);
 if(!composed.passed){result.passed=false;result.retained=composed.retained;result.status=composed.status;}
 return result;
}

static GtsMetalResult143 runMetal143(const void *air,size_t bytes,uint64_t registry,void (*note)(const char *)) {
 GtsMetalResult143 result={};gNote143=note;
 native_bridge_metal_problem_hook=problem143;
 @autoreleasepool {
  note143("Metal143 begin official-frontend=1 API=Objective-C registry=%llu desktop=0",(unsigned long long)registry);
  Class base=objc_getClass("_MTLDevice");size_t size=base?class_getInstanceSize(base):0;
  note143("Metal143 base _MTLDevice=%u instance-bytes=%lu expected=536",unsigned(base!=Nil),(unsigned long)size);
  if(!base||size!=536){note143("FAIL Metal143 device-base-ABI");return result;}
  // iPadOS17 MTLAddDevice asserts _deviceArray != NULL before asking the
  // device any protocol or limits. The public default-device query performs
  // the system's dispatch_once setup; nil is valid before our registration.
  gStage143="system-initialize";note143("Metal143 system-initialize begin API=MTLCreateSystemDefaultDevice nil-allowed=1");
  id<MTLDevice> before=MTLCreateSystemDefaultDevice();
  note143("Metal143 system-initialize returned default-present=%u",unsigned(before!=nil));
  gStage143="native-device-open";
  id<MTLDevice> device=native_bridge_metal_open("/usr/libexec/libvulkan_freedreno.dylib","/private/var/ngpu/cache125",registry,missing143);
  if(!device){note143("FAIL Metal143 device-open");return result;}
  diagnostics143("device-open");
  bool conforms=[(id)device conformsToProtocol:@protocol(MTLDevice)];
  Protocol *spi=objc_getProtocol("MTLDeviceSPI");bool privateConforms=spi&&[(id)device conformsToProtocol:spi];
  note143("Metal143 device name=%s protocol=%u SPI=%u max-buffer=%llu",device.name.UTF8String,unsigned(conforms),unsigned(privateConforms),(unsigned long long)device.maxBufferLength);
  if(!conforms||!privateConforms||device.registryID!=registry||device.maxBufferLength<16512){note143("FAIL Metal143 device-queries");return result;}
  void *metal=dlopen("/System/Library/Frameworks/Metal.framework/Metal",RTLD_NOW|RTLD_LOCAL);
  auto add=metal?reinterpret_cast<void (*)(id)>(dlsym(metal,"MTLAddDevice")):nullptr;
  if(!add){note143("FAIL Metal143 MTLAddDevice-export");return result;}
  gStage143="system-registration";note143("Metal143 system-registration begin initialized=1");add(device);
  note143("Metal143 system-registration returned");gStage143="system-default-query";
  id<MTLDevice> selected=MTLCreateSystemDefaultDevice();
  if(selected!=device){note143("FAIL Metal143 system-default-device");return result;}
  note143("Metal143 system-registration PASS default-device=official-frontend process-only=1");
  diagnostics143("registration");
  id<MTLLibrary> library=native_bridge_metal_library_with_air(air,bytes);
  id<MTLFunction> vertex=[library newFunctionWithName:@"colored_vertex"],fragment=[library newFunctionWithName:@"colored_fragment"];
  if(!library||!vertex||!fragment||vertex.functionType!=MTLFunctionTypeVertex||fragment.functionType!=MTLFunctionTypeFragment){note143("FAIL Metal143 AIR-functions");return result;}
  gStage143="pipeline";
  MTLRenderPipelineDescriptor *pd=[MTLRenderPipelineDescriptor new];pd.vertexFunction=vertex;pd.fragmentFunction=fragment;
  pd.colorAttachments[0].pixelFormat=MTLPixelFormatRGBA8Unorm;pd.colorAttachments[0].writeMask=MTLColorWriteMaskAll;
  NSError *error=nil;note143("Metal143 pipeline begin");id<MTLRenderPipelineState> pipeline=[device newRenderPipelineStateWithDescriptor:pd error:&error];
  if(!pipeline||error){note143("FAIL Metal143 pipeline %s",error.localizedDescription.UTF8String?:"nil pipeline");return result;}note143("Metal143 pipeline ok");
  diagnostics143("pipeline");
  gStage143="resources-and-encoding";
  const float positions[12]={-.5f,-.5f,.5f,-.5f,.5f,.5f,-.5f,-.5f,.5f,.5f,-.5f,.5f};
  const float colors[24]={1,0,0,1,1,0,0,1,1,0,0,1,1,0,0,1,1,0,0,1,1,0,0,1};
  uint8_t vertexBytes[4096],colorBytes[4096],readbackBytes[16512];memset(vertexBytes,0x6d,sizeof vertexBytes);memset(colorBytes,0x3b,sizeof colorBytes);memset(readbackBytes,0xa5,sizeof readbackBytes);
  memcpy(vertexBytes+64,positions,sizeof positions);memcpy(colorBytes+64,colors,sizeof colors);
  id<MTLBuffer> vertices=[device newBufferWithBytes:vertexBytes length:sizeof vertexBytes options:MTLResourceStorageModeShared];
  id<MTLBuffer> colours=[device newBufferWithBytes:colorBytes length:sizeof colorBytes options:MTLResourceStorageModeShared];
  id<MTLBuffer> readback=[device newBufferWithBytes:readbackBytes length:sizeof readbackBytes options:MTLResourceStorageModeShared];
  MTLTextureDescriptor *td=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA8Unorm width:64 height:64 mipmapped:NO];td.storageMode=MTLStorageModePrivate;td.usage=MTLTextureUsageRenderTarget;
  id<MTLTexture> texture=[device newTextureWithDescriptor:td];id<MTLCommandQueue> queue=[device newCommandQueue];
  if(!vertices||!colours||!readback||!texture||!queue||vertices.length!=4096||colours.length!=4096||readback.length!=16512||!vertices.contents||!colours.contents||!readback.contents||texture.width!=64||texture.height!=64||texture.pixelFormat!=MTLPixelFormatRGBA8Unorm){note143("FAIL Metal143 resources");return result;}
  id<MTLCommandBuffer> command=[queue commandBuffer];if(!command){note143("FAIL Metal143 command-buffer");return result;}
  MTLRenderPassDescriptor *pass=[MTLRenderPassDescriptor renderPassDescriptor];pass.colorAttachments[0].texture=texture;pass.colorAttachments[0].loadAction=MTLLoadActionClear;pass.colorAttachments[0].storeAction=MTLStoreActionStore;pass.colorAttachments[0].clearColor=MTLClearColorMake(0,0,1,1);
  id<MTLRenderCommandEncoder> encoder=[command renderCommandEncoderWithDescriptor:pass];if(!encoder){note143("FAIL Metal143 render-encoder");return result;}
  [encoder setRenderPipelineState:pipeline];[encoder setVertexBuffer:vertices offset:64 atIndex:0];[encoder setVertexBuffer:colours offset:64 atIndex:1];
  [encoder setViewport:(MTLViewport){0,0,64,64,0,1}];[encoder setScissorRect:(MTLScissorRect){0,0,64,64}];[encoder setCullMode:MTLCullModeNone];[encoder setTriangleFillMode:MTLTriangleFillModeFill];
  [encoder drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:6];[encoder endEncoding];
  id<MTLBlitCommandEncoder> blit=[command blitCommandEncoder];if(!blit){note143("FAIL Metal143 blit-encoder");return result;}
  [blit copyFromTexture:texture sourceSlice:0 sourceLevel:0 sourceOrigin:MTLOriginMake(0,0,0) sourceSize:MTLSizeMake(64,64,1) toBuffer:readback destinationOffset:64 destinationBytesPerRow:256 destinationBytesPerImage:16384];[blit endEncoding];
  dispatch_semaphore_t done=dispatch_semaphore_create(0);if(!done){note143("FAIL Metal143 completion-semaphore");return result;}
  [command addCompletedHandler:^(id<MTLCommandBuffer>){dispatch_semaphore_signal(done);}];
  // Keep explicit owners before commit too: an Objective-C exception after
  // submission must not unwind the last application references to live work.
  gRetained143=[NSMutableArray arrayWithObjects:device,library,vertex,fragment,pipeline,vertices,colours,readback,texture,queue,command,encoder,blit,nil];
  gStage143="commit-and-completion";
  note143("Metal143 commit begin wait-ms=10000");result.committed=true;[command commit];
  long waited=dispatch_semaphore_wait(done,dispatch_time(DISPATCH_TIME_NOW,10000ull*NSEC_PER_MSEC));result.status=command.status;
  note143("Metal143 completion wait=%ld status=%llu",waited,(unsigned long long)result.status);
  if(waited){
   // Keep every object even if the GPU is complete but completion delivery is
   // still pending. The callback owns its semaphore and references no stack.
   gRetained143=[NSMutableArray arrayWithObjects:device,library,vertex,fragment,pipeline,vertices,colours,readback,texture,queue,command,encoder,blit,nil];
   result.retained=true;note143("FAIL Metal143 timeout all-owners-retained=1");return result;
  }
  gRetained143=nil;gStage143="completed-verification";
  if(result.status!=MTLCommandBufferStatusCompleted||command.error||gMissing143){note143("FAIL Metal143 command status=%llu reason=%s",(unsigned long long)result.status,command.error.localizedDescription.UTF8String?:"missing selector or incomplete");return result;}
  auto out=static_cast<const volatile uint8_t *>(readback.contents);auto vp=static_cast<const volatile uint8_t *>(vertices.contents);auto cp=static_cast<const volatile uint8_t *>(colours.contents);
  if(!out||!vp||!cp){note143("FAIL Metal143 completed-views");return result;}
  for(unsigned i=0;i<4096;++i)if(vp[i]!=vertexBytes[i]||cp[i]!=colorBytes[i]){note143("FAIL Metal143 vertex-bytes index=%u",i);return result;}
  for(unsigned i=0;i<64;++i){if(out[i]!=0xa5||out[16448+i]!=0xa5){note143("FAIL Metal143 readback-guard index=%u",i);return result;}result.guards+=2;}
  for(unsigned y=0;y<64;++y)for(unsigned x=0;x<64;++x){bool red=x>=16&&x<48&&y>=16&&y<48;unsigned at=64+4*(64*y+x);
   if(out[at]!=(red?255:0)||out[at+1]!=0||out[at+2]!=(red?0:255)||out[at+3]!=255){note143("FAIL Metal143 pixel=%u,%u actual=%u,%u,%u,%u",x,y,unsigned(out[at]),unsigned(out[at+1]),unsigned(out[at+2]),unsigned(out[at+3]));return result;}++result.pixels;}
  auto surfaceResult=surface143(device,library,pipeline,vertices,colours,queue);
  if(!surfaceResult.passed){result.retained=surfaceResult.retained;result.status=surfaceResult.status;return result;}
  auto screen=screen143(device,queue,registry);if(!screen.passed){result.retained=screen.retained;result.status=screen.status;return result;}
  // Verify the input guards once more after rendering into imported pages.
  for(unsigned i=0;i<4096;++i)if(vp[i]!=vertexBytes[i]||cp[i]!=colorBytes[i]){note143("FAIL IOSurface143 vertex-data-changed index=%u",i);return result;}
  char problem[200]={};uint64_t total=native_bridge_metal_first_problem(problem,sizeof problem);problem[sizeof problem-1]=0;
  unsigned realEvents=gRealEvents143.load(),missing=gMissing143.load();unsigned failure=gtsMetalDiagnosticFailure138(problem,realEvents,missing);
  diagnostics143("verification");
  if(failure){note143("FAIL Metal143 diagnostics mask=%u total=%llu real-events=%u missing=%u text=%s",failure,(unsigned long long)total,realEvents,missing,problem);return result;}
  note143("Metal143 notices total=%llu actionable=0 real-events=0 missing=0",(unsigned long long)total);
  presentInfo143();
  result.passed=true;note143("Metal143 PASS pixels=%u red=1024 blue=3072 guards=%u vertex-bytes=8192 status=4 API=Objective-C desktop=0",result.pixels,result.guards);
 }
 return result;
}

extern "C" GtsMetalResult143 gtsRunMetal143(const void *air,size_t bytes,uint64_t registry,void (*note)(const char *)) {
 @try {return runMetal143(air,bytes,registry,note);}
 @catch(NSException *exception) {
  // Report the real exception. Never turn a failed registration into a pass.
  note143("FAIL Metal143 exception stage=%s name=%s reason=%s",gStage143,exception.name.UTF8String?:"?",exception.reason.UTF8String?:"?");
  GtsMetalResult143 failed={};failed.retained=(gRetained143!=nil);return failed;
 }
}
