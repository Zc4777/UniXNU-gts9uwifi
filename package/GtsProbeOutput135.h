// Probe-owned diagnostic output. A stopped console must not hold GPU teardown.
// Open nonblocking before checking the inode, so even an unexpected FIFO cannot
// make startup wait. Never truncate or redirect to an unvalidated inode.
static int gtsProbeOutput135(const char *directory) {
 int parent=open(directory,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
 if(parent<0)return errno;
 struct stat st={};int error=0;
 if(fstat(parent,&st))error=errno;
 else if(!S_ISDIR(st.st_mode)||st.st_uid!=geteuid()||(st.st_mode&0022))error=EPERM;
 int output=-1;
 if(!error){output=openat(parent,"probe135.log",O_WRONLY|O_CREAT|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK,0600);if(output<0)error=errno;}
 if(!error){
  if(fstat(output,&st))error=errno;
  else if(!S_ISREG(st.st_mode)||st.st_uid!=geteuid()||st.st_nlink!=1)error=EPERM;
 }
 if(!error&&fchmod(output,0600))error=errno;
 if(!error&&ftruncate(output,0))error=errno;
 if(!error&&dup2(output,STDOUT_FILENO)<0)error=errno;
 if(!error&&dup2(output,STDERR_FILENO)<0)error=errno;
 if(output>=0)close(output);close(parent);
 return error;
}
