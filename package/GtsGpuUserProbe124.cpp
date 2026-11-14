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
 printf("GTSFRONT123 %s",line);fflush(stdout);
 fronttype123(0x41477ff0u);
 for(unsigned i=0;line[i];++i){unsigned char c=line[i];if(c=='\r'||c=='\n')continue;fronttype123(0x41477000u+(c>=32&&c<=126?c:'?'));}
 fronttype123(0x41477ff1u);
}
#include <vulkan/vulkan_core.h>
#include "GtsGpuBridgeIdentity124.h"
static int frontend124() {
 mark(9);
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
 auto get=reinterpret_cast<PFN_vkGetInstanceProcAddr>(dlsym(turnip,"vk_icdGetInstanceProcAddr"));
 auto create=get?reinterpret_cast<PFN_vkCreateInstance>(get(VK_NULL_HANDLE,"vkCreateInstance")):nullptr;
 if(!create){frontlog123("FAIL Vulkan-entry\n");dlclose(turnip);dlclose(bridge);mark(15);return 1;}
 VkApplicationInfo app={};app.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO;app.pApplicationName="GtsFrontend122";app.apiVersion=VK_API_VERSION_1_1;
 VkInstanceCreateInfo info={};info.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO;info.pApplicationInfo=&app;VkInstance instance=VK_NULL_HANDLE;
 frontlog123("Vulkan-instance begin\n");
 VkResult result=create(&info,nullptr,&instance);frontlog123("Vulkan-instance result=%d\n",int(result));
 if(result!=VK_SUCCESS){frontlog123("FAIL Vulkan-instance status=%d\n",int(result));dlclose(turnip);dlclose(bridge);mark(15);return 1;}
 mark(13);
 auto destroy=reinterpret_cast<PFN_vkDestroyInstance>(get(instance,"vkDestroyInstance"));
 auto enumerate=reinterpret_cast<PFN_vkEnumeratePhysicalDevices>(get(instance,"vkEnumeratePhysicalDevices"));
 auto properties=reinterpret_cast<PFN_vkGetPhysicalDeviceProperties>(get(instance,"vkGetPhysicalDeviceProperties"));
 uint32_t count=1;VkPhysicalDevice physical=VK_NULL_HANDLE;
 frontlog123("physical-enumeration begin\n");
 result=enumerate&&properties?enumerate(instance,&count,&physical):VK_ERROR_INITIALIZATION_FAILED;
 bool valid=result==VK_SUCCESS && count==1 && physical!=VK_NULL_HANDLE;
 if(valid){VkPhysicalDeviceProperties props={};properties(physical,&props);valid=props.vendorID==0x5143 && props.deviceType==VK_PHYSICAL_DEVICE_TYPE_INTEGRATED_GPU;
  frontlog123("physical name=%s vendor=%x device=%x api=%x valid=%u\n",props.deviceName,props.vendorID,props.deviceID,props.apiVersion,unsigned(valid));}
 else frontlog123("FAIL physical result=%d count=%u\n",int(result),count);
 if(destroy)destroy(instance,nullptr);else valid=false;
 if(valid)mark(14);else mark(15);
 // Keep actual runtime mappings until process exit: vendor libraries may own TLS
 // destructors whose code must remain mapped. No MTL device or GPU work is issued.
 frontlog123("%s real-libraries=2 physical-discovery=%u Metal-device=0 desktop=0\n",valid?"PASS":"FAIL",unsigned(valid));
 return valid?0:1;
}

int main() {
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
 status=IOServiceClose(connection);connection=0;if(status)return fail("close",status);mark(8);int front=frontend124();IOObjectRelease(service);service=0;return front;
}

