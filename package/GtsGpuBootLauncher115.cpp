// SPDX-License-Identifier: BSD-2-Clause-Patent
// The stock DumpPanic RunAtLoad job is observed on this exact tablet. Spawn the
// owner GPU probe once per boot, then exec the unchanged Apple task with its
// exact original argv, environment, PID, credentials and inherited service ports.
#include <sys/types.h>
#include <sys/stat.h>
#include <sys/file.h>
#include <sys/sysctl.h>
#include <spawn.h>
#include <fcntl.h>
#include <unistd.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
extern char **environ;
static const char original115[]="/usr/libexec/DumpPanic";
static const char probe115[]="/private/var/ngpu/bin/gtsgpuprobe113";
static void log115(const char *stage,int status,int pid=0) {
 int fd=open("/dev/console",O_WRONLY|O_APPEND|O_NOFOLLOW|O_CLOEXEC);
 if(fd>=0){dprintf(fd,"GTSBOOT115 stage=%s status=%d pid=%d\n",stage,status,pid);close(fd);}
}
static int claim115() {
 char boot[64]={};size_t bytes=sizeof boot;
 if(sysctlbyname("kern.bootsessionuuid",boot,&bytes,nullptr,0) || bytes!=37 || boot[36]){log115("boot-id",errno?errno:EINVAL);return -1;}
 for(unsigned i=0;i<36;++i)if(!((boot[i]>='0'&&boot[i]<='9')||(boot[i]>='a'&&boot[i]<='f')||(boot[i]>='A'&&boot[i]<='F')||boot[i]=='-')){log115("boot-id",EINVAL);return -1;}
 int fd=open("/private/var/ngpu/probe115.boot",O_RDWR|O_CREAT|O_NOFOLLOW|O_CLOEXEC,0600);
 if(fd<0){log115("marker-open",errno);return -1;}
 struct stat st={};
 if(fstat(fd,&st) || !S_ISREG(st.st_mode) || st.st_uid!=geteuid()){log115("marker-type",EPERM);close(fd);return -1;}
 if(flock(fd,LOCK_EX|LOCK_NB)){int e=errno;close(fd);log115("marker-busy",e);return -1;}
 char prior[37]={};ssize_t n=pread(fd,prior,sizeof prior,0);
 if(n==37 && !memcmp(prior,boot,37)){close(fd);log115("already-started",0);return -1;}
 // Commit the attempt before spawning: a restarted stock task must never run
 // another GPU qualification in this boot, including after a spawn failure.
 if(ftruncate(fd,0) || pwrite(fd,boot,37,0)!=37 || fsync(fd)){int e=errno?errno:EIO;close(fd);log115("marker-write",e);return -1;}
 return fd; // lock is held until spawn has returned; descriptor is close-on-exec.
}
static void launch115() {
 int marker=claim115();if(marker<0)return;
 posix_spawn_file_actions_t actions;
 int status=posix_spawn_file_actions_init(&actions);
 if(status){close(marker);log115("actions-init",status);return;}
 posix_spawnattr_t attributes;
 status=posix_spawnattr_init(&attributes);
 if(status){posix_spawn_file_actions_destroy(&actions);close(marker);log115("attributes-init",status);return;}
 status=posix_spawn_file_actions_addopen(&actions,STDIN_FILENO,"/dev/null",O_RDONLY,0);
 if(!status)status=posix_spawn_file_actions_addopen(&actions,STDOUT_FILENO,"/dev/console",O_WRONLY|O_APPEND,0);
 if(!status)status=posix_spawn_file_actions_addopen(&actions,STDERR_FILENO,"/dev/console",O_WRONLY|O_APPEND,0);
 pid_t child=0;
 char *args[]={const_cast<char *>(probe115),nullptr};
 // The child is an independent probe, not the parent's XPC service; give it no
 // inherited XPC activation/role environment. Its bootstrap port remains valid.
 char path[]="PATH=/usr/bin:/bin:/usr/sbin:/sbin",tag[]="GTS_GPU_LAUNCH=115";char *env[]={path,tag,nullptr};
 // launchd can clean up the stock task's process group when DumpPanic exits.
 // The independent probe needs its own group while it waits for GPU readiness.
 if(!status)status=posix_spawnattr_setpgroup(&attributes,0);
 if(!status)status=posix_spawnattr_setflags(&attributes,POSIX_SPAWN_SETPGROUP);
 if(!status)status=posix_spawn(&child,probe115,&actions,&attributes,args,env);
 posix_spawnattr_destroy(&attributes);posix_spawn_file_actions_destroy(&actions);close(marker);log115("probe-spawn",status,status?0:child);
}
int main() {
 log115("launcher-enter",0,getpid());
 launch115();
 char *args[]={const_cast<char *>(original115),nullptr};
 log115("continue-DumpPanic",0,getpid());
 execve(original115,args,environ);
 int e=errno;log115("original-exec-failed",e);return 127;
}
