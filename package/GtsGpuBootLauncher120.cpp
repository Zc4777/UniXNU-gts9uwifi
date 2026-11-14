// SPDX-License-Identifier: BSD-2-Clause-Patent
// The stock DumpPanic RunAtLoad job is observed on this exact tablet. Spawn the
// owner GPU probe once per boot, then exec the unchanged Apple task with its
// exact original argv, environment, PID, credentials and inherited service ports.
#include <sys/types.h>
#include <sys/stat.h>
#include <sys/file.h>
#include <sys/sysctl.h>
#include <sys/wait.h>
#include <spawn.h>
#include <stdint.h>
extern "C" int posix_spawnattr_set_launch_type_np(posix_spawnattr_t *, uint8_t);
#include <fcntl.h>
#include <unistd.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
extern char **environ;
static const char original117[]="/usr/libexec/DumpPanic";
static const char probe117[]="/usr/libexec/gtsgpuprobe113";
static void log117(const char *stage,int status,int pid=0) {
 int fd=open("/dev/console",O_WRONLY|O_APPEND|O_NOFOLLOW|O_CLOEXEC);
 if(fd>=0){dprintf(fd,"GTSBOOT117 stage=%s status=%d pid=%d\n",stage,status,pid);close(fd);}
}
static int claim117() {
 char boot[64]={};size_t bytes=sizeof boot;
 if(sysctlbyname("kern.bootsessionuuid",boot,&bytes,nullptr,0) || bytes!=37 || boot[36]){log117("boot-id",errno?errno:EINVAL);return -1;}
 for(unsigned i=0;i<36;++i)if(!((boot[i]>='0'&&boot[i]<='9')||(boot[i]>='a'&&boot[i]<='f')||(boot[i]>='A'&&boot[i]<='F')||boot[i]=='-')){log117("boot-id",EINVAL);return -1;}
 int fd=open("/private/var/ngpu/probe117.boot",O_RDWR|O_CREAT|O_NOFOLLOW|O_CLOEXEC,0600);
 if(fd<0){log117("marker-open",errno);return -1;}
 struct stat st={};
 if(fstat(fd,&st) || !S_ISREG(st.st_mode) || st.st_uid!=geteuid()){log117("marker-type",EPERM);close(fd);return -1;}
 if(flock(fd,LOCK_EX|LOCK_NB)){int e=errno;close(fd);log117("marker-busy",e);return -1;}
 char prior[37]={};ssize_t n=pread(fd,prior,sizeof prior,0);
 if(n==37 && !memcmp(prior,boot,37)){close(fd);log117("already-started",0);return -1;}
 // Commit the attempt before spawning: a restarted stock task must never run
 // another GPU qualification in this boot, including after a spawn failure.
 if(ftruncate(fd,0) || pwrite(fd,boot,37,0)!=37 || fsync(fd)){int e=errno?errno:EIO;close(fd);log117("marker-write",e);return -1;}
 return fd; // lock is held until spawn has returned; descriptor is close-on-exec.
}
// iOS17 permits this signed owner executable and its ordinary child launch.
// Keep Wi-Fi authentication alive through the same observed startup carrier.
extern "C" void gts_network_probe194_start(void);
static int wifiSupervisor193() {
 gts_network_probe194_start();
 for (;;) {
  char *arguments[]={const_cast<char *>("/usr/libexec/unixnu-wpa_supplicant"),
      const_cast<char *>("-Dsheng"),const_cast<char *>("-ien0"),
      const_cast<char *>("-c/private/var/ngpu/etc/wifi/wpa_supplicant.conf"),
      const_cast<char *>("-q"),nullptr};
  char path[]="PATH=/usr/bin:/bin:/usr/sbin:/sbin"; char *environment[]={path,nullptr};
  pid_t child=0;
  int error=posix_spawn(&child,arguments[0],nullptr,nullptr,arguments,environment);
  log117("wifi-spawn193",error,error?0:child);
  if (!error) {
   int status=0;
   pid_t waited;
   do {waited=waitpid(child,&status,0);} while(waited<0 && errno==EINTR);
   log117("wifi-exit193",waited<0?errno:status,child);
  }
  sleep(3);
 }
}
static void launch117() {
 int marker=claim117();if(marker<0)return;
 posix_spawn_file_actions_t actions;
 int status=posix_spawn_file_actions_init(&actions);
 if(status){close(marker);log117("actions-init",status);return;}
 posix_spawnattr_t attributes;
 status=posix_spawnattr_init(&attributes);
 if(status){posix_spawn_file_actions_destroy(&actions);close(marker);log117("attributes-init",status);return;}
 status=posix_spawn_file_actions_addopen(&actions,STDIN_FILENO,"/dev/null",O_RDONLY,0);
 if(!status)status=posix_spawn_file_actions_addopen(&actions,STDOUT_FILENO,"/dev/console",O_WRONLY|O_APPEND,0);
 if(!status)status=posix_spawn_file_actions_addopen(&actions,STDERR_FILENO,"/dev/console",O_WRONLY|O_APPEND,0);
 pid_t child=0;
 char *args[]={const_cast<char *>(probe117),nullptr};
 // The child is an independent probe, not the parent's XPC service; give it no
 // inherited XPC activation/role environment. Its bootstrap port remains valid.
 char path[]="PATH=/usr/bin:/bin:/usr/sbin:/sbin",tag[]="GTS_GPU_LAUNCH=117";char *env[]={path,tag,nullptr};
 // launchd can clean up the stock task's process group when DumpPanic exits.
 // The independent probe needs its own group while it waits for GPU readiness.
 if(!status)status=posix_spawnattr_setpgroup(&attributes,0);
 if(!status)status=posix_spawnattr_setflags(&attributes,POSIX_SPAWN_SETPGROUP);
 if(!status)status=posix_spawn(&child,probe117,&actions,&attributes,args,env);
 log117("probe-spawn",status,status?0:child);
 char *wifiArguments[]={const_cast<char *>("/usr/libexec/gtswifilaunch193"),
     const_cast<char *>("--wifi-supervisor193"),nullptr};
 pid_t wifi=0;
 const int wifiStatus=posix_spawn(&wifi,wifiArguments[0],&actions,&attributes,wifiArguments,env);
 log117("wifi-supervisor193",wifiStatus,wifiStatus?0:wifi);
 posix_spawnattr_destroy(&attributes);posix_spawn_file_actions_destroy(&actions);close(marker);
}
int main(int argc,char **argv) {
 if(argc==2 && !strcmp(argv[1],"--wifi-supervisor193"))return wifiSupervisor193();
 log117("launcher-enter",0,getpid());
 launch117();
 char *args[]={const_cast<char *>(original117),nullptr};
 log117("continue-DumpPanic",0,getpid());
 // Preserve the launchd service launch type while replacing this same PID.
 // Plain execve has no spawn attributes and reset it to NONE on the tablet.
 posix_spawnattr_t attributes;
 int status=posix_spawnattr_init(&attributes);
 if(status){log117("original-attributes-init120",status);return 127;}
 status=posix_spawnattr_setflags(&attributes,POSIX_SPAWN_SETEXEC);
 if(!status)status=posix_spawnattr_set_launch_type_np(&attributes,1);
 if(!status){
  log117("continue-DumpPanic-type1-setexec120",0,getpid());
  status=posix_spawn(nullptr,original117,nullptr,&attributes,args,environ);
 }
 posix_spawnattr_destroy(&attributes);
 log117("original-exec-failed",status?status:EIO);return 127;
}
