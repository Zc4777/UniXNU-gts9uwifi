// SPDX-License-Identifier: BSD-2-Clause-Patent
#import <Foundation/Foundation.h>
#import <SystemConfiguration/SystemConfiguration.h>
#include <arpa/inet.h>
#include <fcntl.h>
#include <ifaddrs.h>
#include <dlfcn.h>
#include <net/if.h>
#include <netinet/in.h>
#include <pthread.h>
#include <sys/sysctl.h>
#include <sys/time.h>
#include <unistd.h>

static void networkLog194(NSString *message) {
 int fd=open("/dev/console",O_WRONLY|O_APPEND|O_NOFOLLOW|O_CLOEXEC);
 if(fd>=0){dprintf(fd,"GTSNET194 %s\n",message.UTF8String);close(fd);}
}
static NSString *networkState194(NSString *key) {
 auto copy=reinterpret_cast<CFPropertyListRef (*)(SCDynamicStoreRef,CFStringRef)>(dlsym(RTLD_DEFAULT,"SCDynamicStoreCopyValue"));
 if(!copy)return @"<dynamic-store unavailable>";
 CFPropertyListRef value=copy(NULL,(__bridge CFStringRef)key);
 if(!value)return @"<none>";
 id object=CFBridgingRelease(value);
 return [[object description] stringByReplacingOccurrencesOfString:@"\n" withString:@" "];
}
static bool networkAddress194(void) {
 struct ifaddrs *list=NULL;bool found=false;
 if(getifaddrs(&list))return false;
 for(struct ifaddrs *entry=list;entry;entry=entry->ifa_next){
  if(!entry->ifa_addr || entry->ifa_addr->sa_family!=AF_INET || strcmp(entry->ifa_name,"en0"))continue;
  const auto *ip=reinterpret_cast<sockaddr_in *>(entry->ifa_addr);
  char text[INET_ADDRSTRLEN]={};inet_ntop(AF_INET,&ip->sin_addr,text,sizeof text);
  if(ip->sin_addr.s_addr){found=true;networkLog194([NSString stringWithFormat:@"en0 address=%s flags=%x",text,entry->ifa_flags]);}
 }
 freeifaddrs(list);return found;
}
static void processes194(void) {
 int mib[]={CTL_KERN,KERN_PROC,KERN_PROC_ALL,0};size_t bytes=0;
 if(sysctl(mib,4,NULL,&bytes,NULL,0))return;
 NSMutableData *data=[NSMutableData dataWithLength:bytes+16*sizeof(kinfo_proc)];bytes=data.length;
 if(sysctl(mib,4,data.mutableBytes,&bytes,NULL,0))return;
 auto *rows=static_cast<kinfo_proc *>(data.mutableBytes);
 for(size_t i=0;i<bytes/sizeof(kinfo_proc);++i){
  const char *name=rows[i].kp_proc.p_comm;
  if(!strstr(name,"Safari") && !strstr(name,"Web") && !strstr(name,"Networking") && strcmp(name,"timed") && strcmp(name,"mDNSResponder"))continue;
  char path[4096]={};
  auto pidpath=reinterpret_cast<int (*)(int,void *,uint32_t)>(dlsym(RTLD_DEFAULT,"proc_pidpath"));
  if(pidpath)pidpath(rows[i].kp_proc.p_pid,path,sizeof path);
  networkLog194([NSString stringWithFormat:@"process pid=%d state=%u name=%s path=%s",rows[i].kp_proc.p_pid,unsigned(rows[i].kp_proc.p_stat),name,path]);
 }
}
static void request194(NSString *address) {
 NSURLSessionConfiguration *configuration=[NSURLSessionConfiguration ephemeralSessionConfiguration];
 configuration.timeoutIntervalForRequest=8;configuration.timeoutIntervalForResource=10;
 NSURLSession *session=[NSURLSession sessionWithConfiguration:configuration];
 dispatch_semaphore_t done=dispatch_semaphore_create(0);
 NSURLSessionDataTask *task=[session dataTaskWithURL:[NSURL URLWithString:address]
   completionHandler:^(NSData *data,NSURLResponse *response,NSError *error){
    NSInteger code=[response isKindOfClass:[NSHTTPURLResponse class]]?[(NSHTTPURLResponse *)response statusCode]:0;
    networkLog194([NSString stringWithFormat:@"request=%@ http=%ld bytes=%lu error=%@/%ld detail=%.180s",address,(long)code,(unsigned long)data.length,error.domain?:@"none",(long)error.code,error.localizedDescription.UTF8String?:""]);
    dispatch_semaphore_signal(done);
   }];
 [task resume];
 if(dispatch_semaphore_wait(done,dispatch_time(DISPATCH_TIME_NOW,12*NSEC_PER_SEC))){[task cancel];networkLog194([@"request deadline " stringByAppendingString:address]);}
 [session invalidateAndCancel];
}
static void *networkProbe194(void *) {
 pthread_set_qos_class_self_np(QOS_CLASS_UTILITY,0);
 @autoreleasepool {
  for(unsigned attempt=0;attempt<24;++attempt){sleep(5);if(networkAddress194())break;if(attempt==23)return NULL;}
  networkLog194([NSString stringWithFormat:@"date=%@ uptime=%.1f",[NSDate date],[NSProcessInfo processInfo].systemUptime]);
  for(NSString *key in @[@"State:/Network/Global/IPv4",@"State:/Network/Global/DNS",@"State:/Network/Interface/en0/IPv4"])
   networkLog194([NSString stringWithFormat:@"%@ %@",key,networkState194(key)]);
  for(NSString *path in @[@"/System/Cryptexes/OS/System/Library/ExtensionKit/Extensions/WebContentExtension.appex/Info.plist",
                          @"/System/Cryptexes/OS/System/Library/ExtensionKit/Extensions/NetworkingExtension.appex/Info.plist"])
   networkLog194([NSString stringWithFormat:@"webkit path=%@ exists=%d",path,[[NSFileManager defaultManager] fileExistsAtPath:path]]);
  processes194();
  request194(@"http://10.10.10.1/");
  request194(@"http://captive.apple.com/hotspot-detect.html");
  request194(@"https://www.apple.com/library/test/success.html");
  for(unsigned i=0;i<4;++i){sleep(20);processes194();}
 }
 return NULL;
}
extern "C" void gts_network_probe194_start(void) {
 pthread_t thread;if(!pthread_create(&thread,NULL,networkProbe194,NULL))pthread_detach(thread);
}
