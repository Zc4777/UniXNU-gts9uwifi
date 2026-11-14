// SPDX-License-Identifier: BSD-2-Clause-Patent
// Runs the same source-bound Turnip jobs as v112 through real IOKit/Mach RPC.
#include <IOKit/IOKitLib.h>
#include <CommonCrypto/CommonDigest.h>
#include <mach/mach.h>
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <dlfcn.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <errno.h>
#include "GtsProbeOutput135.h"
#include "GtsNativeMetalObjects134.h"
#include "NativeAdrenoABI.h"
#include "GtsGpuUserPolicy113.h"
// Same runtime library path used by the pinned AdrenoMetal component. Avoid a
// build SDK's private-framework install-name overriding the target OS's path.
static decltype(&IOServiceOpen) open113;
static decltype(&IOServiceClose) close113;
static decltype(&IOServiceGetMatchingService) matching113;
static decltype(&IOServiceMatching) class113;
static decltype(&IOServiceNameMatching) name113;
static decltype(&IOConnectCallStructMethod) call113;
static decltype(&IOConnectMapMemory64) map113;
static decltype(&IOConnectUnmapMemory64) unmap113;
static decltype(&IOObjectRelease) release113;
#define IOServiceOpen open113
#define IOServiceClose close113
#define IOServiceGetMatchingService matching113
#define IOServiceMatching class113
#define IOServiceNameMatching name113
#define IOConnectCallStructMethod call113
#define IOConnectMapMemory64 map113
#define IOConnectUnmapMemory64 unmap113
#define IOObjectRelease release113
struct GtsRenderBo107 {uint64_t iova,bytes;uint32_t encoded_offset,encoded_bytes;uint8_t digest[32];};
struct GtsRenderCase107 {uint32_t count,target,output_words,ib_index;uint64_t ib_iova,ib_bytes,target_offset;const GtsRenderBo107 *bos;};
#include "GtsGpuRenderAssets107.h"
static io_service_t service;
static io_connect_t connection;
static int selector=-1;
static unsigned checked,completed;
struct Bo {uint64_t handle,bytes;uint32_t token;mach_vm_address_t address;};
static Bo bos[10];
static uint8_t decoded[131072];
static void mark(unsigned n) {if(!service)return;io_connect_t c=0;(void)IOServiceOpen(service,mach_task_self(),0x41471130+n,&c);if(c)IOServiceClose(c);}
static kern_return_t call(unsigned method,const void *in,size_t n,void *out,size_t bytes) {
 uint8_t wire[8+sizeof(NativeAdrenoAbiSubmit)]={};
 uint32_t magic=0x4e544e4c;memcpy(wire,&magic,4);memcpy(wire+4,&method,4);if(n)memcpy(wire+8,in,n);
 size_t actual=bytes;
 kern_return_t s=IOConnectCallStructMethod(connection,(uint32_t)selector,wire,n+8,out,&actual);
 return !s && actual!=bytes?kIOReturnUnderrun:s;
}
static void report(const char *text) {
 printf("GTSUSER113 %s\n",text);fflush(stdout);
 if(connection && selector>=0){NativeAdrenoAbiMetadata m={};m.handle=bos[0].handle;m.bytes=(uint32_t)strlen(text);if(m.bytes>63)m.bytes=63;memcpy(m.text,text,m.bytes);(void)call(9,&m,sizeof m,nullptr,0);}
}
static int fail(const char *where,uint32_t status) {
 char text[64];snprintf(text,sizeof text,"FAIL %s status=%x done=%u checked=%u",where,status,completed,checked);report(text);mark(15);
 // No speculative free after a failed fence. The original client's close path retains unsafe resources.
 return 1;
}
static int hex(char c){return c>='0' && c<='9'?c-'0':c>='a' && c<='f'?c-'a'+10:-1;}
static bool decode(unsigned round,unsigned i) {
 const auto &b=gtsRenderCases107[round].bos[i];
 if(b.bytes>sizeof decoded || b.encoded_bytes>b.bytes || uint64_t(b.encoded_offset)+2ull*b.encoded_bytes>sizeof(gtsRenderEncoded107)-1)return false;
 memset(decoded,0,(size_t)b.bytes);
 for(unsigned j=0;j<b.encoded_bytes;++j){int hi=hex(gtsRenderEncoded107[b.encoded_offset+j*2]),lo=hex(gtsRenderEncoded107[b.encoded_offset+j*2+1]);if(hi<0 || lo<0)return false;decoded[j]=(uint8_t)((hi<<4)|lo);}
 unsigned char digest[CC_SHA256_DIGEST_LENGTH];CC_SHA256(decoded,(CC_LONG)b.bytes,digest);return !memcmp(digest,b.digest,32);
}

#include <stdarg.h>
static void fronttype123(uint32_t type) {
 if(!service)return;io_connect_t c=0;(void)IOServiceOpen(service,mach_task_self(),type,&c);
 // The marker path returns Unsupported before allocating a client. Never retain one.
 if(c)IOServiceClose(c);
}
static void frontlog123(const char *format,...) {
 char line[256];va_list args;va_start(args,format);int count=vsnprintf(line,sizeof line,format,args);va_end(args);
 if(count<0)strlcpy(line,"format-error",sizeof line);
 if(count>=int(sizeof line))memcpy(line+sizeof(line)-5,"...",4);
 fronttype123(0x41477ff0u);
 for(unsigned i=0;line[i];++i){unsigned char c=line[i];if(c=='\r'||c=='\n')continue;fronttype123(0x41477000u+(c>=32&&c<=126?c:'?'));}
 fronttype123(0x41477ff1u);
 printf("GTSFRONT123 %s",line);fflush(stdout);
}
#include <vulkan/vulkan_core.h>
#include "GtsGpuBridgeIdentity124.h"

struct GtsCopyResult132 {bool passed,retained,committed;unsigned checked;uint64_t status;};
static GtsCopyResult132 runtimeCopy132(void *bridge,void *device,void *source) {
 GtsCopyResult132 result={};
 auto bufferNew=reinterpret_cast<void *(*)(void *,uint64_t,uint64_t,const void *)>(dlsym(bridge,"nmb_buffer_new"));
 auto bufferRelease=reinterpret_cast<void (*)(void *)>(dlsym(bridge,"nmb_buffer_release"));
 auto contents=reinterpret_cast<void *(*)(const void *)>(dlsym(bridge,"nmb_buffer_contents"));
 auto length=reinterpret_cast<uint64_t (*)(const void *)>(dlsym(bridge,"nmb_buffer_length"));
 auto queueNew=reinterpret_cast<void *(*)(void *)>(dlsym(bridge,"nmb_queue_new"));
 auto queueRelease=reinterpret_cast<void (*)(void *)>(dlsym(bridge,"nmb_queue_release"));
 auto commandNew=reinterpret_cast<void *(*)(void *)>(dlsym(bridge,"nmb_command_buffer_new"));
 auto commandRelease=reinterpret_cast<void (*)(void *)>(dlsym(bridge,"nmb_command_buffer_release"));
 auto encoderNew=reinterpret_cast<void *(*)(void *)>(dlsym(bridge,"nmb_blit_encoder_new"));
 auto encoderDiscard=reinterpret_cast<void (*)(void *)>(dlsym(bridge,"nmb_encoder_discard"));
 auto encoderEnd=reinterpret_cast<bool (*)(void *)>(dlsym(bridge,"nmb_encoder_end"));
 auto copyBuffer=reinterpret_cast<bool (*)(void *,void *,uint64_t,void *,uint64_t,uint64_t)>(dlsym(bridge,"nmb_blit_copy_buffer"));
 auto commit=reinterpret_cast<bool (*)(void *)>(dlsym(bridge,"nmb_command_buffer_commit"));
 auto wait=reinterpret_cast<int (*)(void *,uint64_t)>(dlsym(bridge,"nmb_command_buffer_wait"));
 auto status=reinterpret_cast<uint64_t (*)(const void *)>(dlsym(bridge,"nmb_command_buffer_status"));
 auto commandError=reinterpret_cast<size_t (*)(const void *,char *,size_t)>(dlsym(bridge,"nmb_command_buffer_error"));
 auto lastError=reinterpret_cast<const char *(*)()>(dlsym(bridge,"nmb_last_error"));
 if(!bufferNew||!bufferRelease||!contents||!length||!queueNew||!queueRelease||!commandNew||!commandRelease||!encoderNew||!encoderDiscard||!encoderEnd||!copyBuffer||!commit||!wait||!status||!commandError||!lastError){frontlog123("FAIL runtime-copy exports\n");return result;}
 uint32_t initial[1024];for(unsigned i=0;i<1024;++i)initial[i]=0xa5b60000u^i;
 void *destination=nullptr,*queue=nullptr,*command=nullptr,*encoder=nullptr;const char *failed=nullptr;bool attempted=false;
 frontlog123("runtime-copy begin bytes=3968 source-offset=64 destination-offset=64 guards=128 timeout-ms=10000\n");
 do {
  destination=bufferNew(device,sizeof initial,0,initial);if(!destination){failed="destination";break;}
  if(length(destination)!=sizeof initial || !contents(destination)){failed="destination-view";break;}
  queue=queueNew(device);if(!queue){failed="queue";break;}
  command=commandNew(queue);if(!command){failed="command-buffer";break;}
  encoder=encoderNew(command);if(!encoder){failed="blit-encoder";break;}
  if(!copyBuffer(encoder,source,64,destination,64,3968)){failed="encode-copy";break;}
  // The C API consumes the encoder even when end_encoding returns an error.
  bool ended=encoderEnd(encoder);encoder=nullptr;if(!ended){failed="end-encoder";break;}
  frontlog123("runtime-copy commit begin\n");attempted=true;result.committed=commit(command);
  if(!result.committed){failed="commit";break;}
  int waited=wait(command,10000);result.status=status(command);
  frontlog123("runtime-copy wait=%d command-status=%llu\n",waited,(unsigned long long)result.status);
  if(waited || result.status!=4){failed="completion";break;}
  auto src=static_cast<const volatile uint32_t *>(contents(source));auto dst=static_cast<const volatile uint32_t *>(contents(destination));
  if(!src || !dst || length(source)!=4096 || length(destination)!=4096){failed="completed-views";break;}
  for(unsigned i=0;i<1024;++i){
   uint32_t sourceExpected=i==0?0x1250c0deu:i==1023?0x1250beefu:0x12500000u+i;
   uint32_t expected=i>=16 && i<1008?sourceExpected:initial[i];
   if(src[i]!=sourceExpected || dst[i]!=expected){frontlog123("FAIL runtime-copy word=%u source=%x/%x destination=%x/%x\n",i,src[i],sourceExpected,dst[i],expected);failed="GPU-result-or-guard";break;}
   ++result.checked;
  }
  if(failed)break;result.passed=true;
 }while(false);
 if(failed){const char *why=lastError();frontlog123("FAIL runtime-copy step=%s reason=%s\n",failed,why?why:"none");}
 if(attempted){
  result.status=status(command);char error[256]={};size_t n=commandError(command,error,sizeof error);error[sizeof error-1]=0;
  if(n)frontlog123("runtime-copy command-error=%s\n",error);
  if(n || result.status!=4)result.passed=false;
  // A timeout/refused wait is not completion. Retain every involved owner
  // rather than initiating teardown of potentially live GPU resources.
  bool terminal=result.status==4 || result.status==5;
  if(!terminal && (result.committed || result.status!=0)){
   result.retained=true;result.passed=false;frontlog123("FAIL runtime-copy pending-retained=1 command-status=%llu no-release=1\n",(unsigned long long)result.status);return result;
  }
 }
 if(encoder)encoderDiscard(encoder);if(command)commandRelease(command);if(queue)queueRelease(queue);if(destination)bufferRelease(destination);
 frontlog123("runtime-copy %s checked=%u source-words=1024 copied-words=992 guard-words=32 committed=%u command-status=%llu\n",result.passed?"PASS":"FAIL",result.checked,unsigned(result.committed),(unsigned long long)result.status);
 return result;
}


struct GtsComputeResult133 {bool passed,retained,committed;unsigned checked;uint64_t status;};
static GtsComputeResult133 runtimeCompute133(void *bridge,void *device,void *library) {
 GtsComputeResult133 result={};
 auto functionNew=reinterpret_cast<void *(*)(void *,const char *)>(dlsym(bridge,"nmb_function_new"));
 auto functionRelease=reinterpret_cast<void (*)(void *)>(dlsym(bridge,"nmb_function_release"));
 auto functionType=reinterpret_cast<uint64_t (*)(const void *)>(dlsym(bridge,"nmb_function_type"));
 auto pipelineNew=reinterpret_cast<void *(*)(void *,void *)>(dlsym(bridge,"nmb_compute_pipeline_new"));
 auto pipelineRelease=reinterpret_cast<void (*)(void *)>(dlsym(bridge,"nmb_compute_pipeline_release"));
 auto maxThreads=reinterpret_cast<uint64_t (*)(const void *)>(dlsym(bridge,"nmb_compute_pipeline_max_threads"));
 auto executionWidth=reinterpret_cast<uint64_t (*)(const void *)>(dlsym(bridge,"nmb_compute_pipeline_execution_width"));
 auto bufferNew=reinterpret_cast<void *(*)(void *,uint64_t,uint64_t,const void *)>(dlsym(bridge,"nmb_buffer_new"));
 auto bufferRelease=reinterpret_cast<void (*)(void *)>(dlsym(bridge,"nmb_buffer_release"));
 auto contents=reinterpret_cast<void *(*)(const void *)>(dlsym(bridge,"nmb_buffer_contents"));
 auto length=reinterpret_cast<uint64_t (*)(const void *)>(dlsym(bridge,"nmb_buffer_length"));
 auto queueNew=reinterpret_cast<void *(*)(void *)>(dlsym(bridge,"nmb_queue_new"));
 auto queueRelease=reinterpret_cast<void (*)(void *)>(dlsym(bridge,"nmb_queue_release"));
 auto commandNew=reinterpret_cast<void *(*)(void *)>(dlsym(bridge,"nmb_command_buffer_new"));
 auto commandRelease=reinterpret_cast<void (*)(void *)>(dlsym(bridge,"nmb_command_buffer_release"));
 auto encoderNew=reinterpret_cast<void *(*)(void *)>(dlsym(bridge,"nmb_compute_encoder_new"));
 auto encoderDiscard=reinterpret_cast<void (*)(void *)>(dlsym(bridge,"nmb_encoder_discard"));
 auto encoderEnd=reinterpret_cast<bool (*)(void *)>(dlsym(bridge,"nmb_encoder_end"));
 auto setPipeline=reinterpret_cast<bool (*)(void *,void *)>(dlsym(bridge,"nmb_compute_set_pipeline"));
 auto setBuffer=reinterpret_cast<bool (*)(void *,uint32_t,void *,uint64_t,uint32_t)>(dlsym(bridge,"nmb_encoder_set_buffer"));
 auto setBytes=reinterpret_cast<bool (*)(void *,uint32_t,const void *,size_t,uint32_t)>(dlsym(bridge,"nmb_encoder_set_bytes"));
 auto dispatch=reinterpret_cast<bool (*)(void *,const uint64_t *,const uint64_t *,bool)>(dlsym(bridge,"nmb_compute_dispatch"));
 auto commit=reinterpret_cast<bool (*)(void *)>(dlsym(bridge,"nmb_command_buffer_commit"));
 auto wait=reinterpret_cast<int (*)(void *,uint64_t)>(dlsym(bridge,"nmb_command_buffer_wait"));
 auto status=reinterpret_cast<uint64_t (*)(const void *)>(dlsym(bridge,"nmb_command_buffer_status"));
 auto commandError=reinterpret_cast<size_t (*)(const void *,char *,size_t)>(dlsym(bridge,"nmb_command_buffer_error"));
 auto lastError=reinterpret_cast<const char *(*)()>(dlsym(bridge,"nmb_last_error"));
 if(!functionNew||!functionRelease||!functionType||!pipelineNew||!pipelineRelease||!maxThreads||!executionWidth||!bufferNew||!bufferRelease||!contents||!length||!queueNew||!queueRelease||!commandNew||!commandRelease||!encoderNew||!encoderDiscard||!encoderEnd||!setPipeline||!setBuffer||!setBytes||!dispatch||!commit||!wait||!status||!commandError||!lastError){frontlog123("FAIL runtime-compute exports\n");return result;}
 float input[1024],output[1024];for(unsigned i=0;i<1024;++i){input[i]=i>=16&&i<272?float(3*(i-16)+1):-8192.0f;output[i]=-4096.0f;}
 void *function=nullptr,*pipeline=nullptr,*source=nullptr,*destination=nullptr,*queue=nullptr,*command=nullptr,*encoder=nullptr;const char *failed=nullptr;bool attempted=false;
 frontlog123("runtime-compute begin AIR-function=scale_and_offset threads=256 group=64 input-offset=64 output-offset=64 timeout-ms=10000\n");
 do {
  function=functionNew(library,"scale_and_offset");if(!function){failed="function";break;}
  if(functionType(function)!=3){failed="function-type";break;}
  frontlog123("runtime-compute pipeline begin\n");pipeline=pipelineNew(device,function);if(!pipeline){failed="pipeline";break;}
  uint64_t maximum=maxThreads(pipeline),width=executionWidth(pipeline);frontlog123("runtime-compute pipeline ok max-threads=%llu width=%llu\n",(unsigned long long)maximum,(unsigned long long)width);
  if(maximum<64 || !width || width>maximum){failed="pipeline-limits";break;}
  source=bufferNew(device,sizeof input,0,input);if(!source){failed="input-buffer";break;}
  destination=bufferNew(device,sizeof output,0,output);if(!destination){failed="output-buffer";break;}
  if(length(source)!=4096||length(destination)!=4096||!contents(source)||!contents(destination)){failed="buffer-views";break;}
  queue=queueNew(device);if(!queue){failed="queue";break;}
  command=commandNew(queue);if(!command){failed="command-buffer";break;}
  encoder=encoderNew(command);if(!encoder){failed="compute-encoder";break;}
  if(!setPipeline(encoder,pipeline)){failed="set-pipeline";break;}
  if(!setBuffer(encoder,0,source,64,0)||!setBuffer(encoder,0,destination,64,1)){failed="set-buffers";break;}
  const float scale=2.0f;if(!setBytes(encoder,0,&scale,sizeof scale,2)){failed="set-scale";break;}
  const uint64_t size[3]={256,1,1},group[3]={64,1,1};if(!dispatch(encoder,size,group,true)){failed="dispatch";break;}
  bool ended=encoderEnd(encoder);encoder=nullptr;if(!ended){failed="end-encoder";break;}
  frontlog123("runtime-compute commit begin\n");attempted=true;result.committed=commit(command);if(!result.committed){failed="commit";break;}
  int waited=wait(command,10000);result.status=status(command);frontlog123("runtime-compute wait=%d command-status=%llu\n",waited,(unsigned long long)result.status);
  if(waited||result.status!=4){failed="completion";break;}
  auto src=static_cast<const volatile float *>(contents(source));auto dst=static_cast<const volatile float *>(contents(destination));
  if(!src||!dst||length(source)!=4096||length(destination)!=4096){failed="completed-views";break;}
  for(unsigned i=0;i<1024;++i){float expected=i>=16&&i<272?float(7*(i-16)+2):output[i];
   if(src[i]!=input[i]||dst[i]!=expected){uint32_t actual=0,wanted=0;float value=dst[i];memcpy(&actual,&value,4);memcpy(&wanted,&expected,4);frontlog123("FAIL runtime-compute word=%u output-bits=%x expected=%x\n",i,actual,wanted);failed="GPU-result-or-guard";break;}++result.checked;}
  if(failed)break;result.passed=true;
 }while(false);
 if(failed){const char *why=lastError();frontlog123("FAIL runtime-compute step=%s reason=%s\n",failed,why?why:"none");}
 if(attempted){result.status=status(command);char error[256]={};size_t n=commandError(command,error,sizeof error);error[sizeof error-1]=0;if(n)frontlog123("runtime-compute command-error=%s\n",error);if(n||result.status!=4)result.passed=false;
  bool terminal=result.status==4||result.status==5;if(!terminal&&(result.committed||result.status!=0)){result.retained=true;result.passed=false;frontlog123("FAIL runtime-compute pending-retained=1 command-status=%llu no-release=1\n",(unsigned long long)result.status);return result;}}
 if(encoder)encoderDiscard(encoder);if(command)commandRelease(command);if(queue)queueRelease(queue);if(destination)bufferRelease(destination);if(source)bufferRelease(source);if(pipeline)pipelineRelease(pipeline);if(function)functionRelease(function);
 frontlog123("runtime-compute %s checked=%u computed=256 guards=768 input-words=1024 committed=%u command-status=%llu\n",result.passed?"PASS":"FAIL",result.checked,unsigned(result.committed),(unsigned long long)result.status);
 return result;
}

struct GtsRenderResult134 {bool passed,retained,committed;unsigned pixels,guards;uint64_t status;};
static GtsRenderResult134 runtimeRender134(void *bridge,void *rawDevice,void *rawLibrary) {
 GtsRenderResult134 result={};auto device=static_cast<NmbDevice *>(rawDevice);auto library=static_cast<NmbLibrary *>(rawLibrary);
#define NMB134(local,name) auto local=reinterpret_cast<decltype(&name)>(dlsym(bridge,#name))
 NMB134(functionNew,nmb_function_new);NMB134(functionRelease,nmb_function_release);NMB134(functionType,nmb_function_type);
 NMB134(pipelineNew,nmb_render_pipeline_new);NMB134(pipelineRelease,nmb_render_pipeline_release);
 NMB134(textureNew,nmb_texture_new);NMB134(textureRelease,nmb_texture_release);NMB134(textureDescribe,nmb_texture_describe);
 NMB134(bufferNew,nmb_buffer_new);NMB134(bufferRelease,nmb_buffer_release);NMB134(contents,nmb_buffer_contents);NMB134(length,nmb_buffer_length);
 NMB134(queueNew,nmb_queue_new);NMB134(queueRelease,nmb_queue_release);NMB134(commandNew,nmb_command_buffer_new);NMB134(commandRelease,nmb_command_buffer_release);
 NMB134(renderNew,nmb_render_encoder_new);NMB134(blitNew,nmb_blit_encoder_new);NMB134(encoderEnd,nmb_encoder_end);NMB134(encoderDiscard,nmb_encoder_discard);
 NMB134(setPipeline,nmb_render_set_pipeline);NMB134(setBuffer,nmb_encoder_set_buffer);NMB134(setViewport,nmb_render_set_viewport);
 NMB134(setScissor,nmb_render_set_scissor);NMB134(setRaster,nmb_render_set_raster);NMB134(draw,nmb_render_draw);NMB134(copyTexture,nmb_blit_texture_to_buffer);
 NMB134(commit,nmb_command_buffer_commit);NMB134(wait,nmb_command_buffer_wait);NMB134(status,nmb_command_buffer_status);NMB134(commandError,nmb_command_buffer_error);NMB134(lastError,nmb_last_error);
#undef NMB134
 if(!functionNew||!functionRelease||!functionType||!pipelineNew||!pipelineRelease||!textureNew||!textureRelease||!textureDescribe||!bufferNew||!bufferRelease||!contents||!length||!queueNew||!queueRelease||!commandNew||!commandRelease||!renderNew||!blitNew||!encoderEnd||!encoderDiscard||!setPipeline||!setBuffer||!setViewport||!setScissor||!setRaster||!draw||!copyTexture||!commit||!wait||!status||!commandError||!lastError){frontlog123("FAIL runtime-render exports\n");return result;}
 // Two triangles cover exactly pixels [16,48) in both axes at a 64x64 viewport.
 // Constant primary colours and half-integer sample positions avoid a tolerance at edges.
 const float positions[12]={-.5f,-.5f,.5f,-.5f,.5f,.5f,-.5f,-.5f,.5f,.5f,-.5f,.5f};
 const float colors[24]={1,0,0,1,1,0,0,1,1,0,0,1,1,0,0,1,1,0,0,1,1,0,0,1};
 uint8_t vertexBytes[4096],colorBytes[4096],readbackBytes[16512];memset(vertexBytes,0x6d,sizeof vertexBytes);memset(colorBytes,0x3b,sizeof colorBytes);memset(readbackBytes,0xa5,sizeof readbackBytes);
 memcpy(vertexBytes+64,positions,sizeof positions);memcpy(colorBytes+64,colors,sizeof colors);
 NmbFunction *vertex=nullptr,*fragment=nullptr;NmbRenderPipeline *pipeline=nullptr;NmbTexture *texture=nullptr;
 NmbBuffer *vertices=nullptr,*colours=nullptr,*readback=nullptr;NmbQueue *queue=nullptr;NmbCommandBuffer *command=nullptr;NmbEncoder *encoder=nullptr;
 const char *failed=nullptr;bool attempted=false;
 frontlog123("runtime-render begin AIR=colored_vertex+colored_fragment RGBA8Unorm=64x64 triangles=2 red-square=32x32 blue-clear=1 readback-offset=64 timeout-ms=10000\n");
 do {
  vertex=functionNew(library,"colored_vertex");if(!vertex){failed="vertex-function";break;}
  fragment=functionNew(library,"colored_fragment");if(!fragment){failed="fragment-function";break;}
  if(functionType(vertex)!=1||functionType(fragment)!=2){failed="function-types";break;}
  NmbRenderPipelineDescriptor pd={};pd.vertex=vertex;pd.fragment=fragment;pd.colors[0].format=70;pd.colors[0].write_mask=15;pd.samples=1;pd.topology=3;pd.rasterization=1;
  frontlog123("runtime-render pipeline begin\n");pipeline=pipelineNew(device,&pd);if(!pipeline){failed="pipeline";break;}frontlog123("runtime-render pipeline ok\n");
  NmbTextureDescriptor td={};td.type=2;td.format=70;td.width=64;td.height=64;td.depth=1;td.levels=1;td.samples=1;td.array_length=1;td.usage=4;td.options=32;
  texture=textureNew(device,&td);if(!texture){failed="texture";break;}
  NmbTextureDescriptor actual={};textureDescribe(texture,&actual);
  if(actual.type!=td.type||actual.format!=td.format||actual.width!=64||actual.height!=64||actual.depth!=1||actual.levels!=1||actual.samples!=1||actual.array_length!=1){failed="texture-description";break;}
  vertices=bufferNew(device,sizeof vertexBytes,0,vertexBytes);if(!vertices){failed="vertex-buffer";break;}
  colours=bufferNew(device,sizeof colorBytes,0,colorBytes);if(!colours){failed="color-buffer";break;}
  readback=bufferNew(device,sizeof readbackBytes,0,readbackBytes);if(!readback){failed="readback-buffer";break;}
  if(length(vertices)!=sizeof vertexBytes||length(colours)!=sizeof colorBytes||length(readback)!=sizeof readbackBytes||!contents(vertices)||!contents(colours)||!contents(readback)){failed="buffer-views";break;}
  queue=queueNew(device);if(!queue){failed="queue";break;}command=commandNew(queue);if(!command){failed="command-buffer";break;}
  NmbRenderPassDescriptor pass={};pass.colors[0].texture=texture;pass.colors[0].load=2;pass.colors[0].store=1;pass.colors[0].clear[2]=1;pass.colors[0].clear[3]=1;pass.width=64;pass.height=64;pass.array_length=1;pass.samples=1;
  encoder=renderNew(command,&pass);if(!encoder){failed="render-encoder";break;}
  if(!setPipeline(encoder,pipeline)){failed="set-pipeline";break;}
  if(!setBuffer(encoder,1,vertices,64,0)||!setBuffer(encoder,1,colours,64,1)){failed="set-vertex-buffers";break;}
  const double viewport[6]={0,0,64,64,0,1};const uint64_t scissor[4]={0,0,64,64};
  if(!setViewport(encoder,viewport)||!setScissor(encoder,scissor)||!setRaster(encoder,0,0,0)){failed="raster-state";break;}
  if(!draw(encoder,3,0,6,1,0)){failed="draw";break;}
  bool ended=encoderEnd(encoder);encoder=nullptr;if(!ended){failed="end-render";break;}
  encoder=blitNew(command);if(!encoder){failed="blit-encoder";break;}
  const uint64_t origin[3]={0,0,0},size[3]={64,64,1};
  if(!copyTexture(encoder,texture,0,0,origin,size,readback,64,256,16384)){failed="texture-readback";break;}
  ended=encoderEnd(encoder);encoder=nullptr;if(!ended){failed="end-blit";break;}
  frontlog123("runtime-render commit begin\n");attempted=true;result.committed=commit(command);if(!result.committed){failed="commit";break;}
  int waited=wait(command,10000);result.status=status(command);frontlog123("runtime-render wait=%d command-status=%llu\n",waited,(unsigned long long)result.status);
  if(waited||result.status!=4){failed="completion";break;}
  auto out=static_cast<const volatile uint8_t *>(contents(readback));auto vp=static_cast<const volatile uint8_t *>(contents(vertices));auto cp=static_cast<const volatile uint8_t *>(contents(colours));
  if(!out||!vp||!cp||length(readback)!=sizeof readbackBytes||length(vertices)!=sizeof vertexBytes||length(colours)!=sizeof colorBytes){failed="completed-views";break;}
  for(unsigned i=0;i<4096;++i)if(vp[i]!=vertexBytes[i]||cp[i]!=colorBytes[i]){failed="vertex-data-changed";break;}
  if(failed)break;
  for(unsigned i=0;i<64;++i){if(out[i]!=0xa5||out[16448+i]!=0xa5){failed="readback-guard";break;}result.guards+=2;}
  if(failed)break;
  for(unsigned y=0;y<64&&!failed;++y)for(unsigned x=0;x<64;++x){bool red=x>=16&&x<48&&y>=16&&y<48;unsigned at=64+4*(64*y+x);
   if(out[at]!=(red?255:0)||out[at+1]!=0||out[at+2]!=(red?0:255)||out[at+3]!=255){frontlog123("FAIL runtime-render pixel=%u,%u actual=%u,%u,%u,%u expected=%s\n",x,y,unsigned(out[at]),unsigned(out[at+1]),unsigned(out[at+2]),unsigned(out[at+3]),red?"red":"blue");failed="GPU-pixels";break;}++result.pixels;}
  if(failed)break;result.passed=true;
 }while(false);
 if(failed){const char *why=lastError();frontlog123("FAIL runtime-render step=%s reason=%s\n",failed,why?why:"none");}
 if(attempted){result.status=status(command);char error[256]={};size_t n=commandError(command,error,sizeof error);error[sizeof error-1]=0;if(n)frontlog123("runtime-render command-error=%s\n",error);if(n||result.status!=4)result.passed=false;
  bool terminal=result.status==4||result.status==5;if(!terminal&&(result.committed||result.status!=0)){result.retained=true;result.passed=false;frontlog123("FAIL runtime-render pending-retained=1 command-status=%llu no-release=1\n",(unsigned long long)result.status);return result;}}
 if(encoder)encoderDiscard(encoder);if(command)commandRelease(command);if(queue)queueRelease(queue);if(readback)bufferRelease(readback);if(colours)bufferRelease(colours);if(vertices)bufferRelease(vertices);if(texture)textureRelease(texture);if(pipeline)pipelineRelease(pipeline);if(fragment)functionRelease(fragment);if(vertex)functionRelease(vertex);
 frontlog123("runtime-render %s pixels=%u red=1024 blue=3072 guard-bytes=%u vertex-bytes=8192 committed=%u command-status=%llu\n",result.passed?"PASS":"FAIL",result.pixels,result.guards,unsigned(result.committed),(unsigned long long)result.status);
 return result;
}

static int frontend135() {
 mark(9);
 // Keep Mesa serial binning; runtime jobs now use the native A7xx BR/BV frame.
 // Select Mesa's real serial-binning
 // implementation before loading either library (debug flags cache on first use).
 if(setenv("TU_DEBUG","nocb",1)) {frontlog123("FAIL runtime-config TU_DEBUG=nocb\n");mark(15);return 1;}
 frontlog123("runtime-config TU_DEBUG=nocb legacy-BR=1 runtime-A7xx-frame=130\n");
 frontlog123("output135 stdout-stderr=file path=/private/var/ngpu/probe135.log serial-first=1\n");
 frontlog123("begin real-Turnip=1 real-metal2vulkan=1 desktop-publish=0\n");
 frontlog123("load bridge begin\n");
 void *bridge=dlopen("/usr/libexec/libgts_metal_bridge.dylib",RTLD_NOW|RTLD_LOCAL);
 if(!bridge){frontlog123("FAIL bridge-load %s\n",dlerror());mark(15);return 1;}
 mark(10);frontlog123("load bridge ok\n");
 auto runtime=reinterpret_cast<const char *(*)()>(dlsym(bridge,"nmb_runtime_build"));
 auto fixture=reinterpret_cast<const void *(*)(size_t *)>(dlsym(bridge,"nmb_fixture_air"));
 if(!runtime || !fixture){frontlog123("FAIL bridge-exports\n");dlclose(bridge);mark(15);return 1;}
 size_t fixtureBytes=0;const uint8_t *air=static_cast<const uint8_t *>(fixture(&fixtureBytes));const char *identity=runtime();
 unsigned identityStatus=gtsBridgeIdentity124(identity,air,fixtureBytes);
 frontlog123("bridge identity=%u AIR-bytes=%lu magic=%02x%02x%02x%02x\n",identityStatus,(unsigned long)fixtureBytes,air&&fixtureBytes>=4?air[0]:0,air&&fixtureBytes>=4?air[1]:0,air&&fixtureBytes>=4?air[2]:0,air&&fixtureBytes>=4?air[3]:0);
 if(identityStatus){frontlog123("FAIL bridge-identity status=%u (1=runtime 2=size 3=hash)\n",identityStatus);dlclose(bridge);mark(15);return 1;}
 frontlog123("bridge runtime=%s AIR-bytes=%lu loaded=1\n",identity,(unsigned long)fixtureBytes);
 mark(11);
 setenv("TU_DARWIN_SERVICE","NativeAdrenoGpuPublished",1);setenv("TU_DARWIN_OPEN_TYPE","0x4147",1);
 frontlog123("load Turnip begin\n");
 void *turnip=dlopen("/usr/libexec/libvulkan_freedreno.dylib",RTLD_NOW|RTLD_LOCAL);
 if(!turnip){frontlog123("FAIL Turnip-load %s\n",dlerror());dlclose(bridge);mark(15);return 1;}
 mark(12);frontlog123("load Turnip ok\n");

 // Enter the actual Rust runtime. It discovers one physical device and opens
 // its logical Vulkan device; do not consume an extra discovery connection here.
 auto deviceOpen=reinterpret_cast<void *(*)(const char *,const char *)>(dlsym(bridge,"nmb_device_open"));
 auto deviceRelease=reinterpret_cast<void (*)(void *)>(dlsym(bridge,"nmb_device_release"));
 auto deviceName=reinterpret_cast<size_t (*)(const void *,char *,size_t)>(dlsym(bridge,"nmb_device_name"));
 auto lastError=reinterpret_cast<const char *(*)()>(dlsym(bridge,"nmb_last_error"));
 auto lastWarning=reinterpret_cast<size_t (*)(char *,size_t)>(dlsym(bridge,"nmb_last_warning"));
 auto libraryNew=reinterpret_cast<void *(*)(void *,const void *,size_t,bool)>(dlsym(bridge,"nmb_library_new"));
 auto libraryRelease=reinterpret_cast<void (*)(void *)>(dlsym(bridge,"nmb_library_release"));
 auto functionCount=reinterpret_cast<uint32_t (*)(const void *)>(dlsym(bridge,"nmb_library_function_count"));
 auto bufferNew=reinterpret_cast<void *(*)(void *,uint64_t,uint64_t,const void *)>(dlsym(bridge,"nmb_buffer_new"));
 auto bufferRelease=reinterpret_cast<void (*)(void *)>(dlsym(bridge,"nmb_buffer_release"));
 auto bufferContents=reinterpret_cast<void *(*)(const void *)>(dlsym(bridge,"nmb_buffer_contents"));
 auto bufferLength=reinterpret_cast<uint64_t (*)(const void *)>(dlsym(bridge,"nmb_buffer_length"));
 auto bufferAddress=reinterpret_cast<uint64_t (*)(const void *)>(dlsym(bridge,"nmb_buffer_gpu_address"));
 if(!deviceOpen||!deviceRelease||!deviceName||!lastError||!lastWarning||!libraryNew||!libraryRelease||!functionCount||!bufferNew||!bufferRelease||!bufferContents||!bufferLength||!bufferAddress){frontlog123("FAIL runtime-exports\n");mark(15);return 1;}
 frontlog123("runtime-device begin max-opens=3 VA-MiB=16 BO-MiB=4\n");
 void *device=deviceOpen("/usr/libexec/libvulkan_freedreno.dylib","/private/var/ngpu/cache125");
 if(!device){const char *error=lastError();frontlog123("FAIL runtime-device %s\n",error?error:"no runtime reason");
  char warning[256]={};size_t warningBytes=lastWarning(warning,sizeof warning);warning[sizeof warning-1]=0;
  frontlog123("runtime-warning bytes=%lu %s\n",(unsigned long)warningBytes,warningBytes?warning:"none");mark(15);return 1;}
 mark(13);char name[128]={};size_t nameBytes=deviceName(device,name,sizeof name);name[sizeof name-1]=0;
 frontlog123("runtime-device ok name=%s name-bytes=%lu\n",name,(unsigned long)nameBytes);
 bool valid=nameBytes>0;void *library=nullptr,*buffer=nullptr;uint32_t functions=0,words=0;
 if(!valid)frontlog123("FAIL runtime-device-name\n");
 if(valid){frontlog123("AIR-library begin bytes=%lu\n",(unsigned long)fixtureBytes);library=libraryNew(device,air,fixtureBytes,true);
  if(!library){const char *error=lastError();frontlog123("FAIL AIR-library %s\n",error?error:"no runtime reason");valid=false;}
  else {functions=functionCount(library);valid=functions>0;frontlog123("AIR-library functions=%u valid=%u\n",functions,unsigned(valid));}}
 uint32_t initial[1024];for(unsigned i=0;i<1024;++i)initial[i]=0x12500000u+i;
 if(valid){frontlog123("runtime-buffer begin bytes=4096 options=shared application-submit=0 init-submit=bounded8\n");buffer=bufferNew(device,sizeof initial,0,initial);
  if(!buffer){const char *error=lastError();frontlog123("FAIL runtime-buffer %s\n",error?error:"no runtime reason");valid=false;}
  else {uint64_t bytes=bufferLength(buffer),address=bufferAddress(buffer);auto data=static_cast<volatile uint32_t *>(bufferContents(buffer));
   valid=data && bytes==sizeof initial && address>=0x100000000ull && address<=0x100000000ull+GtsUserVaBytes125-sizeof initial;
   if(valid){for(unsigned i=0;i<1024;++i){if(data[i]!=initial[i]){valid=false;break;}++words;}
    if(valid){data[0]=0x1250c0deu;data[1023]=0x1250beefu;valid=data[0]==0x1250c0deu && data[1023]==0x1250beefu;}}
   frontlog123("runtime-buffer bytes=%llu GPU-VA=%llx CPU-words=%u write-ok=%u\n",(unsigned long long)bytes,(unsigned long long)address,words,unsigned(valid));}}
 unsigned gpuChecked=0;bool appSubmitted=false;
 if(valid){auto copied=runtimeCopy132(bridge,device,buffer);gpuChecked=copied.checked;appSubmitted=copied.committed;
  if(copied.retained){mark(15);frontlog123("FAIL runtime-execution pending-retained=1 device-library-source-retained=1\n");return 1;}valid=copied.passed;}
 unsigned computeChecked=0;bool computeSubmitted=false;
 if(valid){auto computed=runtimeCompute133(bridge,device,library);computeChecked=computed.checked;computeSubmitted=computed.committed;
  if(computed.retained){mark(15);frontlog123("FAIL runtime-execution compute-pending-retained=1 device-library-source-retained=1\n");return 1;}valid=computed.passed;}
 unsigned renderPixels=0,renderGuards=0;bool renderSubmitted=false;
 if(valid){auto rendered=runtimeRender134(bridge,device,library);renderPixels=rendered.pixels;renderGuards=rendered.guards;renderSubmitted=rendered.committed;
  if(rendered.retained){mark(15);frontlog123("FAIL runtime-execution render-pending-retained=1 device-library-source-retained=1\n");return 1;}valid=rendered.passed;}
 if(buffer)bufferRelease(buffer);if(library)libraryRelease(library);
 frontlog123("runtime-device release begin\n");deviceRelease(device);frontlog123("runtime-device release returned\n");
 if(valid)mark(14);else mark(15);
 // Keep vendor runtime mappings for thread-local destructors until process exit.
 frontlog123("%s runtime-results AIR-functions=%u CPU-words=%u copy-submit=%u GPU-copy-checked=%u compute-submit=%u GPU-compute-checked=%u\n",valid?"PASS":"FAIL",functions,words,unsigned(appSubmitted),gpuChecked,unsigned(computeSubmitted),computeChecked);
 frontlog123("%s runtime-finish release-returned=1 render-submit=%u GPU-render-pixels=%u render-guards=%u init-submit=bounded8 desktop=0 output=file135\n",valid?"PASS":"FAIL",unsigned(renderSubmitted),renderPixels,renderGuards);

 return valid?0:1;
}

int main() {
 // The launcher inherits /dev/console for both streams. Route before any GPU
 // work, including library diagnostics and Turnip's fprintf during destruction.
 int outputError=gtsProbeOutput135("/private/var/ngpu");
 if(outputError)return 1;
 setvbuf(stdout,nullptr,_IOLBF,0);printf("GTSUSER113 started pid=%d genuine-userspace=1 Metal=0\n",getpid());
 void *iokit=dlopen("/System/Library/Frameworks/IOKit.framework/IOKit",RTLD_NOW|RTLD_LOCAL);
 if(!iokit)return fail("dlopen-IOKit",0);
#define LOAD113(var,symbol) var=reinterpret_cast<decltype(var)>(dlsym(iokit,symbol));if(!var)return fail(symbol,0)
 LOAD113(open113,"IOServiceOpen");LOAD113(close113,"IOServiceClose");LOAD113(matching113,"IOServiceGetMatchingService");
 LOAD113(class113,"IOServiceMatching");LOAD113(name113,"IOServiceNameMatching");LOAD113(call113,"IOConnectCallStructMethod");
 LOAD113(map113,"IOConnectMapMemory64");LOAD113(unmap113,"IOConnectUnmapMemory64");LOAD113(release113,"IOObjectRelease");
#undef LOAD113
 // The board publishes the service before its delayed GPU qualification completes.
 bool announced=false;
 for(unsigned second=0;second<300;++second){
  if(!service)service=IOServiceGetMatchingService(MACH_PORT_NULL,IOServiceMatching("NativeAdrenoGpuPublished"));
  if(!service)service=IOServiceGetMatchingService(MACH_PORT_NULL,IOServiceNameMatching("NativeAdrenoGpu"));
  if(service){if(!announced){mark(0);announced=true;}kern_return_t s=IOServiceOpen(service,mach_task_self(),0x4147,&connection);if(!s && connection)break;connection=0;}
  sleep(1);
 }
 if(!connection)return fail("open-timeout",0);mark(1);
 uint32_t probe[2]={0x4e544e4c,0xffffffffu};
 for(unsigned s=0;s<256;++s){size_t n=0;if(!IOConnectCallStructMethod(connection,s,probe,sizeof probe,nullptr,&n)){selector=(int)s;break;}}
 if(selector<0)return fail("selectors",0);mark(2);
 NativeAdrenoAbiParams params={};kern_return_t status=call(1,nullptr,0,&params,sizeof params);
 if(status || params.abi_version!=2 || params.input_bits!=48)return fail("query",status);
 NativeAdrenoAbiDeviceInfo info={};status=call(15,nullptr,0,&info,sizeof info);
 if(status || info.chip_id!=0x43050a01 || info.va_start>0x100000000ull || info.va_size<0x100000ull)return fail("device-info",status);
 report("OPEN ABI2 A740 true-task-VM=1");
 const auto &last=gtsRenderCases107[2];
 for(unsigned i=0;i<10;++i){
  const auto &b=last.bos[i];NativeAdrenoAbiBoAlloc req={b.bytes,12,1};NativeAdrenoAbiBoAllocReply out={};status=call(2,&req,sizeof req,&out,sizeof out);
  if(status || !out.handle)return fail("alloc",status);bos[i].handle=out.handle;bos[i].bytes=b.bytes;
  NativeAdrenoAbiBoMap map={out.handle,b.iova,3,0,2,0};NativeAdrenoAbiBoMapReply mapped={};status=call(3,&map,sizeof map,&mapped,sizeof mapped);
  if(status || mapped.iova!=b.iova)return fail("gpu-map",status);
  NativeAdrenoAbiBoCpuMap request={out.handle};NativeAdrenoAbiBoCpuMapReply view={};status=call(13,&request,sizeof request,&view,sizeof view);
  if(status || !view.token || view.bytes!=b.bytes || view.reserved)return fail("cpu-lease",status);bos[i].token=view.token;
  mach_vm_size_t bytes=view.bytes;status=IOConnectMapMemory64(connection,view.token,mach_task_self(),&bos[i].address,&bytes,kIOMapAnywhere|kIOMapWriteCombineCache);
  if(status || !bos[i].address || bytes!=view.bytes)return fail("cpu-map",status);
 }
 mark(3);
 printf("GTSCONT121 cycles=%u submissions=%u buffers=10 reuse=1 Metal=0\n",GtsUserCycles121,GtsUserSubmissions121);
 for(unsigned cycle=0;cycle<GtsUserCycles121;++cycle){
 for(unsigned round=0;round<3;++round){
  const auto &task=gtsRenderCases107[round];
  for(unsigned i=0;i<10;++i){if(!decode(round,i))return fail("asset-hash",i);memcpy((void *)bos[i].address,decoded,(size_t)bos[i].bytes);}
  __sync_synchronize();
  auto pixels=(volatile uint32_t *)(bos[task.target].address+task.target_offset);
  for(unsigned i=0;i<task.output_words;++i)if(pixels[i]!=(round==2?0x5a5a5a5au:0xdeadbeefu))return fail("initial-pixels",i);
  NativeAdrenoAbiSubmit submit={};submit.buffer_count=1;submit.buffers[0]={bos[task.ib_index].handle,task.ib_iova,task.ib_bytes};NativeAdrenoAbiSubmitReply reply={};
  status=call(5,&submit,sizeof submit,&reply,sizeof reply);if(status || reply.fence!=24+cycle*3+round)return fail("submit",status);
  NativeAdrenoAbiWaitFence wait={reply.fence,2000000000ull};status=call(6,&wait,sizeof wait,nullptr,0);if(status)return fail("wait",status);
  __sync_synchronize();
  auto shadow=(volatile uint32_t *)(bos[9].address+bos[9].bytes-4096);unsigned errors=0,triangle=0,other=0;
  for(unsigned i=0;i<1024;++i)if(shadow[i]!=(i<16?pixels[i]:0x10900000u+i))++errors;
  for(unsigned i=0;i<task.output_words;++i){uint32_t v=pixels[i];
   if(round==0){if(v!=(i<512?0xc0ffee42u:0xdeadbeefu))++errors;}
   else if(round==1){if(v!=i*3+0x1000)++errors;}
   else if(v==0xff0080ffu || v==0xff007fffu)++triangle;else if(v!=0xffff0000u)++other;
   ++checked;
  }
  if(round==2 && (triangle<480 || triangle>544 || other))++errors;
  char text[64];snprintf(text,sizeof text,"cycle=%u case=%u fence=%llu errors=%u tri=%u other=%u",cycle,round,(unsigned long long)reply.fence,errors,triangle,other);report(text);
  if(errors)return fail("readback",errors);++completed;if(!cycle)mark(4+round);
 }
 }
 for(unsigned i=0;i<10;++i){
  status=IOConnectUnmapMemory64(connection,bos[i].token,mach_task_self(),bos[i].address);if(status)return fail("cpu-unmap",status);bos[i].address=0;
  NativeAdrenoAbiBoCpuUnmap unlease={bos[i].handle,bos[i].token,0};status=call(14,&unlease,sizeof unlease,nullptr,0);if(status)return fail("cpu-unlease",status);
  NativeAdrenoAbiBoFree free={bos[i].handle};status=call(4,&free,sizeof free,nullptr,0);if(status)return fail("free",status);bos[i]={};
 }
 char summary[64];snprintf(summary,sizeof summary,"PASS cycles=%u completed=%u checked=%u freed=10",GtsUserCycles121,completed,checked);report(summary);mark(7);
 status=IOServiceClose(connection);connection=0;if(status)return fail("close",status);mark(8);int front=frontend135();IOObjectRelease(service);service=0;return front;
}

