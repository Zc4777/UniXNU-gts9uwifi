#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#include <IOKit/IOKitLib.h>
#include <dlfcn.h>
#include <pthread.h>
#include <pwd.h>
#include <unistd.h>
#include <sys/stat.h>
#include "NativeBridgeMetalFrontend.h"
#include "GpuScanoutClient.h"
#include "GtsPluginTrace147.h"
#include "PrimeShaders205.h"
@interface _MTLDevice : NSObject @end
@interface NativeAdrenoMetalDevice : _MTLDevice
- (id)initWithAcceleratorPort:(unsigned)port;
@end
namespace {
static io_service_t service144;static id<MTLDevice> device144;static pthread_mutex_t logGate144=PTHREAD_MUTEX_INITIALIZER;
static decltype(&IOServiceOpen) open144;static decltype(&IOServiceClose) close144;static decltype(&IOConnectCallStructMethod) call144;static decltype(&IOConnectMapMemory64) map144;static decltype(&IOConnectUnmapMemory64) unmap144;
static void line144(const char *text){if(!open144||!service144)return;pthread_mutex_lock(&logGate144);io_connect_t c=0;open144(service144,mach_task_self(),0x41477ff0,&c);for(unsigned i=0;text[i]&&i<220;++i){unsigned char b=text[i];if(b>=32&&b<=126)open144(service144,mach_task_self(),0x41477000u+b,&c);}open144(service144,mach_task_self(),0x41477ff1,&c);pthread_mutex_unlock(&logGate144);}
static void missing144(const char *cls,const char *selector){char text[224];snprintf(text,sizeof text,"Desktop144 missing %s %s",cls,selector);line144(text);}
static void problem144(const char *problem){
 // Cache-only pipeline misses precede the real compile; keep a few examples
 // without spending the bounded serial text channel on every such query.
 static unsigned cacheMisses;
 if(problem && strstr(problem,"BinaryArchiveMiss") && __atomic_add_fetch(&cacheMisses,1,__ATOMIC_RELAXED)>4)return;
 char text[224];snprintf(text,sizeof text,"Desktop144 problem %.190s",problem?problem:"<null>");line144(text);
}
struct PrimeArgs205 {std::string root;};
static bool firstFrame205;
static uint64_t millis205(){return clock_gettime_nsec_np(CLOCK_UPTIME_RAW)/1000000;}
static void *prime205(void *opaque) {
 const std::string root=static_cast<PrimeArgs205 *>(opaque)->root;
 delete static_cast<PrimeArgs205 *>(opaque);
 pthread_setname_np("gts-metal-prime");
 pthread_set_qos_class_self_np(QOS_CLASS_BACKGROUND,0);
 // The desktop never waits for priming. Start only after an actual GPU copy
 // reached the panel, then leave two quiet seconds after the last submission.
 while(!__atomic_load_n(&firstFrame205,__ATOMIC_ACQUIRE))usleep(100000);
 uint64_t quiet=0;
 for(;;){const uint64_t now=millis205();
  if(native_bridge_metal_recent_commits(250000)){quiet=0;}
  else if(!quiet)quiet=now;
  else if(now-quiet>=2000)break;
  usleep(100000);
 }
 @autoreleasepool {@try {
  line144("GTSWARM205 start scope=QuartzCore idle-only=1 persistent=1");
  // The embedded list names just this OS's QuartzCore animation library. No
  // system directory scan and no fixed boot delay are needed.
  prime::run(device144,root,0,std::string(),false);
  char line[180];snprintf(line,sizeof line,"GTSWARM205 done libraries=%u/%u made=%u resumed=%u",
   native_prime_libraries_done,native_prime_libraries_total,native_prime_made,native_prime_functions_resumed);
  line144(line);
 } @catch(NSException *exception){
  char line[180];snprintf(line,sizeof line,"GTSWARM205 exception %.130s",exception.name.UTF8String?:"unknown");line144(line);
 }}
 return nullptr;
}
static void *telemetry205(void *) {
 pthread_setname_np("gts-metal-stats");
 pthread_set_qos_class_self_np(QOS_CLASS_UTILITY,0);
 for(unsigned sample=0;sample<24;++sample){
  sleep(10);
  @autoreleasepool {
   char table[8192]={};native_bridge_metal_telemetry(table,sizeof table);
   char *save=nullptr;
   for(char *row=strtok_r(table,"\n",&save);row;row=strtok_r(nullptr,"\n",&save)){
    const bool wanted=!strncmp(row,"T pipeline ",11)||!strncmp(row,"T compile ",10)||
      !strncmp(row,"VP ",3)||!strncmp(row,"SC ",3)||!strncmp(row,"SCb ",4)||
      !strncmp(row,"PR compiling=",13)||!strncmp(row,"FL ",3);
    if(wanted){char line[224];snprintf(line,sizeof line,"GTSMETAL205 process=%s sample=%u %.150s",getprogname()?:"?",sample+1,row);line144(line);}
   }
  }
 }
 return nullptr;
}
static void startBackground205(const char *root,bool desktop) {
 pthread_t stats;if(!pthread_create(&stats,nullptr,telemetry205,nullptr))pthread_detach(stats);
 if(!desktop)return;
 pthread_attr_t attr;pthread_attr_init(&attr);pthread_attr_setstacksize(&attr,8u<<20);
 PrimeArgs205 *args=new PrimeArgs205{root};pthread_t worker;
 const int status=pthread_create(&worker,&attr,prime205,args);
 if(!status)pthread_detach(worker);else delete args;
 pthread_attr_destroy(&attr);
 char line[120];snprintf(line,sizeof line,"GTSWARM205 queued=%u waits-for-first-frame=1 scope=QuartzCore",unsigned(!status));line144(line);
}

struct Transport144 {io_connect_t port=0;unsigned selector=0;};
static int wire144(void *ctx,uint32_t method,const void *in,size_t bytes,void *out,size_t length){auto &t=*static_cast<Transport144*>(ctx);if(bytes>48)return kIOReturnBadArgument;uint8_t request[56]={};uint32_t header[2]={0x4e544e4c,0x7000+method};memcpy(request,header,8);if(bytes)memcpy(request+8,in,bytes);size_t actual=length;int status=call144(t.port,t.selector,request,8+bytes,out,&actual);return !status&&actual!=length?kIOReturnUnderrun:status;}
static void *serve144(void*) {
 @autoreleasepool {
  pthread_set_qos_class_self_np(QOS_CLASS_USER_INTERACTIVE,0);Transport144 transport;int status=open144(service144,mach_task_self(),0x4148,&transport.port);char text[224];snprintf(text,sizeof text,"Desktop144 presenter-open status=%x",status);line144(text);if(status||!transport.port)return nullptr;
  uint32_t probe[2]={0x4e544e4c,~0u};bool found=false;for(unsigned i=0;i<256;++i){size_t n=0;if(!call144(transport.port,i,probe,8,nullptr,&n)){transport.selector=i;found=true;break;}}
  if(!found){line144("Desktop144 presenter-selector unavailable");close144(transport.port);return nullptr;}
  gpuscanout::Transport io={&transport,wire144,[](void*c,uint64_t*a,uint64_t*n)->int{return map144(static_cast<Transport144*>(c)->port,0x5343,mach_task_self(),a,n,kIOMapAnywhere);},[](void*,uint32_t){}};
  gpuscanout::Stats stats={};gpuscanout::Client *client=new gpuscanout::Client;
  bool ready=client->open(device144,io,&stats);snprintf(text,sizeof text,"Desktop144 presenter-ready=%u step=%d error=%x",unsigned(ready),stats.step,stats.error);line144(text);
  if(ready){uint64_t reported=0,failed=0;while(client->serveOne(500)){if(stats.frames)__atomic_store_n(&firstFrame205,true,__ATOMIC_RELEASE);if((stats.frames&&(!reported||stats.frames-reported>=60))||stats.failures>failed){reported=stats.frames;failed=stats.failures;snprintf(text,sizeof text,"Desktop144 frames=%llu failures=%llu verified=%llu differing-rows=%llu last-ms=%u",(unsigned long long)stats.frames,(unsigned long long)stats.failures,(unsigned long long)stats.verified,(unsigned long long)stats.mismatchRows,stats.lastMs);line144(text);}}}
  // The native close abandons any offered frame to the existing display fallback.
  close144(transport.port);line144("Desktop144 presenter-stopped fallback=CPU");
 }
 return nullptr;
}
}
@implementation NativeAdrenoMetalDevice
+ (void)load {char line[160];snprintf(line,sizeof line,"Plugin161 image-loaded process=%s",getprogname()?:"<null>");gtsPluginTrace147(line);}
- (id)initWithAcceleratorPort:(unsigned)port {
 char entered[160];snprintf(entered,sizeof entered,"Plugin161 init-enter process=%s port=%u",getprogname()?:"<null>",port);gtsPluginTrace147(entered);
 self=[super init];if(!self){gtsPluginTrace147("Plugin161 refused super-init=nil");return nil;}
 if(!port){gtsPluginTrace147("Plugin161 refused accelerator-port=0");return nil;}
 const char *process=getprogname();
 const bool desktop=process&&!strcmp(process,"backboardd");
 const bool settings=process&&(!strcmp(process,"Preferences")||!strcmp(process,"iconservicesagent"));
 if(!desktop&&!settings){gtsPluginTrace147("Plugin161 refused process");return nil;}
 static bool attempted=false;@synchronized([NativeAdrenoMetalDevice class]) {
  if(attempted)return device144;attempted=true;
  void *io=dlopen("/System/Library/Frameworks/IOKit.framework/IOKit",RTLD_NOW|RTLD_LOCAL);if(!io){gtsPluginTrace147("Plugin161 refused IOKit-dlopen");return nil;}
#define GET144(field,symbol) field=reinterpret_cast<decltype(field)>(dlsym(io,#symbol))
  GET144(open144,IOServiceOpen);GET144(close144,IOServiceClose);GET144(call144,IOConnectCallStructMethod);GET144(map144,IOConnectMapMemory64);GET144(unmap144,IOConnectUnmapMemory64);
#undef GET144
  auto retain=reinterpret_cast<decltype(&IOObjectRetain)>(dlsym(io,"IOObjectRetain"));auto entry=reinterpret_cast<decltype(&IORegistryEntryGetRegistryEntryID)>(dlsym(io,"IORegistryEntryGetRegistryEntryID"));
  if(!open144||!close144||!call144||!map144||!unmap144||!retain||!entry){char flags[160];snprintf(flags,sizeof flags,"Plugin161 exports open=%u close=%u call=%u map=%u unmap=%u retain=%u registry=%u",unsigned(open144!=nullptr),unsigned(close144!=nullptr),unsigned(call144!=nullptr),unsigned(map144!=nullptr),unsigned(unmap144!=nullptr),unsigned(retain!=nullptr),unsigned(entry!=nullptr));gtsPluginTrace147(flags);return nil;}service144=port;retain(port);line144(desktop?"Desktop144 plugin-enter process=backboardd":"Plugin161 settings-client-enter");
  setenv("TU_DARWIN_SERVICE","IOAcceleratorES",1);unsetenv("TU_DEBUG");setenv("NMB_LOG_STDERR","0",1);unsetenv("SHENG_LOG_GPU");
  line144("GTSCOLOUR200 render-mode=auto concurrent-binning=upstream GMEM-memory-side-swap=upstream");
  // Upstream73d582f work placement and runtime compiler policy, iOS17 ABI.
  // Restore the complete upstream work-placement and pipeline warm pass.
  unsetenv("NATIVE_METAL_FLOW");
  setenv("METAL2VULKAN_COMPILE_ON_ASKING_THREAD","1",1);
  setenv("NATIVE_METAL_SINGLE_SAMPLE","1",1);
  unsetenv("SHENG_DIAG");unsetenv("SHENG_GPU_TRACE");
  line144("GTSMETAL200 upstream=73d582f Turnip=199 flow=7 single-sample=1 compile-on-caller=1");
  uint64_t registry=0;if(entry(port,&registry)||!registry){line144("Desktop144 registry failed");return nil;}
  // Resolve the resident Turnip next to this plugin.
  Dl_info image148={};char turnip148[1024]={};
  if(!dladdr(reinterpret_cast<const void *>(&serve144),&image148)||!image148.dli_fname||strlcpy(turnip148,image148.dli_fname,sizeof turnip148)>=sizeof turnip148){line144("Plugin161 refused bundle-location");return nil;}
  char *slash148=strrchr(turnip148,'/');if(!slash148){line144("Plugin161 refused bundle-directory");return nil;}
  size_t left148=sizeof turnip148-size_t(slash148+1-turnip148);
  if(strlcpy(slash148+1,"libgts_turnip199.dylib",left148)>=left148||access(turnip148,R_OK)){line144("Plugin161 refused bundle-Turnip-readable");return nil;}
  line144("Plugin161 layout=bundle-bridge bundle-Turnip-readable=1");
  // Match the official frontend's plain IOSurface/framebuffer policy.
  if(desktop)setenv("CA_DISABLE_FRAMEBUFFER_COMPRESSION","1",1);
  if(desktop)CFPreferencesSetAppValue(CFSTR("CAEnableFramebufferCompression"),kCFBooleanFalse,kCFPreferencesCurrentApplication);
  CFPreferencesSetAppValue(CFSTR("CAEnableIOSurfaceCompression"),kCFBooleanFalse,kCFPreferencesCurrentApplication);
  native_bridge_metal_problem_hook=problem144;
  char cacheRoot[1024]={},tempRoot[1024]={},userRoot[1024]={},cache[1200]={};
  size_t cacheLength=confstr(_CS_DARWIN_USER_CACHE_DIR,cacheRoot,sizeof cacheRoot);
  size_t tempLength=confstr(_CS_DARWIN_USER_TEMP_DIR,tempRoot,sizeof tempRoot);
  if(!cacheLength||cacheLength>sizeof cacheRoot)cacheRoot[0]=0;
  if(!tempLength||tempLength>sizeof tempRoot)tempRoot[0]=0;
  if(const passwd *user=desktop?getpwuid(getuid()):nullptr;user&&user->pw_dir&&user->pw_dir[0]=='/') {
   int n=snprintf(userRoot,sizeof userRoot,"%s/Library/Caches/com.apple.backboardd",user->pw_dir);
   if(n<0||size_t(n)>=sizeof userRoot||(mkdir(userRoot,0700)&&errno!=EEXIST))userRoot[0]=0;
  }
  const char *bases[]={userRoot,cacheRoot,tempRoot,"/tmp","/private/var/tmp"};
  size_t selected=0;
  for(;selected<sizeof bases/sizeof *bases;++selected) {
   const char *base=bases[selected];
   if(base[0]!='/')continue;
   snprintf(cache,sizeof cache,"%s/gts-metal144",base);
   if(mkdir(cache,0700)&&errno!=EEXIST)continue;
   struct stat st={};
   if(!stat(cache,&st)&&S_ISDIR(st.st_mode)&&!access(cache,W_OK|X_OK))break;
  }
  const bool writable=selected<sizeof bases/sizeof *bases;
  if(!writable) {
   const char *base=cacheRoot[0]=='/'?cacheRoot:tempRoot[0]=='/'?tempRoot:"/private/var/tmp";
   snprintf(cache,sizeof cache,"%s/gts-metal144",base);
  }
  // The runtime still uses a writable cache. An unwritable directory, including its nested
  // build directory, is treated as a cache miss instead of aborting Vulkan device creation.
  if(setenv("METAL2VULKAN_SHADER_CACHE_OPTIONAL","1",1)) {
   line144("Plugin161 cache-option failed");
   if(!writable)return nil;
  }
  char cacheStatus[112];
  snprintf(cacheStatus,sizeof cacheStatus,"Plugin161 device-open cache-writable=%u candidate=%zu",unsigned(writable),selected);
  line144(cacheStatus);
  @try {
   device144=(id<MTLDevice>)native_bridge_metal_open(turnip148,cache,registry,missing144);
  } @catch(NSException *exception) {
   char failure[224];
   snprintf(failure,sizeof failure,"Plugin161 device-open exception %.178s",exception.name.UTF8String?:"unknown");
   line144(failure);
  }
  if(!device144){line144("Desktop144 device-open failed");return nil;}
  startBackground205(cache,desktop);
  if(!desktop){line144("Plugin161 settings-device-returned");return device144;}
  pthread_t thread;int started=pthread_create(&thread,nullptr,serve144,nullptr);if(!started)pthread_detach(thread);char text[128];snprintf(text,sizeof text,"Desktop144 device-returned presenter-thread=%d",started);line144(text);return device144;
 }
}
@end
