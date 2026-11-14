// SPDX-License-Identifier: BSD-2-Clause-Patent
// Explicit setup-skip policy; called on mounted persistent Data before launchd.
#include <sys/param.h>
#include <sys/systm.h>
#include <sys/proc.h>
#include <sys/sysproto.h>
#include <sys/fcntl.h>
#include <sys/stat.h>
#include <sys/stdio.h>
#include <sys/mount.h>
#include <sys/vnode.h>
#include <sys/vnode_if.h>
#include <sys/uio.h>
#include <kern/kalloc.h>
#include <pexpert/pexpert.h>
#include "GtsPlist66.h"
#define GS_INPUT66 65536u
#define GS_OUTPUT66 98304u
static const uint8_t empty66[]={0x62,0x70,0x6c,0x69,0x73,0x74,0x30,0x30,0xd0,0x08,0,0,0,0,0,0,1,1,0,0,0,0,0,0,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,9};
static const struct GtsPref66 main66[]={{"SetupDone",1},{"SetupFinishedAllSteps",1},{"SetupVersion",11},{"daemonizeNeedsToRun",0}};
static const struct GtsPref66 mini66[]={{"ShouldRunDiagnosticsMiniBuddy",0},{"ShouldRunHSA2MiniBuddy",0},{"ShouldRunKeychainSyncMiniBuddy",0},{"ShouldRunMesaMiniBuddy",0},{"ShouldRunPaymentMiniBuddy",0},{"ShouldRunStandardMiniBuddy",0},{"SilentICDPUpgrade",0}};
static int read66(const char *path,uint8_t *buffer,size_t *size,int *present,mount_t mount,vfs_context_t ctx){
 vnode_t vp=NULLVP;int error=vnode_open(path,FREAD|O_NOFOLLOW,0,0,&vp,ctx);*present=0;*size=0;
 if(error==ENOENT)return 0;if(error)return error;*present=1;
 struct vnode_attr va;VATTR_INIT(&va);VATTR_WANTED(&va,va_data_size);VATTR_WANTED(&va,va_uid);VATTR_WANTED(&va,va_nlink);
 error=vnode_getattr(vp,&va,ctx);
 if(!error&&(vnode_vtype(vp)!=VREG||vnode_mount(vp)!=mount||(va.va_uid!=0&&va.va_uid!=501)||va.va_nlink!=1||va.va_data_size>GS_INPUT66))error=EINVAL;
 if(!error){int resid=0;*size=(size_t)va.va_data_size;error=vn_rdwr(UIO_READ,vp,(caddr_t)buffer,(int)*size,0,UIO_SYSSPACE,IO_NOAUTH,vfs_context_ucred(ctx),&resid,vfs_context_proc(ctx));if(!error&&resid)error=EIO;}
 int close_error=vnode_close(vp,FREAD,ctx);return error?error:close_error;
}
static int unlink66(proc_t p,uint64_t scratch,const char *path){int error=copyout(path,scratch,strlen(path)+1);if(error)return error;struct unlink_args args={.path=scratch};int32_t result=0;return unlink(p,&args,&result);}
static int rename66(proc_t p,uint64_t scratch,const char *from,const char *to,unsigned flags){
 int error=copyout(from,scratch,strlen(from)+1);if(!error)error=copyout(to,scratch+256,strlen(to)+1);if(error)return error;
 struct renameatx_np_args args={.fromfd=AT_FDCWD,.from=scratch,.tofd=AT_FDCWD,.to=scratch+256,.flags=flags};int32_t result=0;return renameatx_np(p,&args,&result);
}
static int create66(const char *path,const uint8_t *bytes,size_t size,unsigned uid,mount_t mount,vfs_context_t ctx){
 vnode_t vp=NULLVP;int error=vnode_open(path,O_CREAT|O_EXCL|O_NOFOLLOW|FWRITE,0600,0,&vp,ctx);if(error)return error;
 if(vnode_vtype(vp)!=VREG||vnode_mount(vp)!=mount)error=EINVAL;
 if(!error){int resid=0;error=vn_rdwr(UIO_WRITE,vp,(caddr_t)(uintptr_t)bytes,(int)size,0,UIO_SYSSPACE,IO_NOAUTH|IO_UNIT,vfs_context_ucred(ctx),&resid,vfs_context_proc(ctx));if(!error&&resid)error=EIO;}
 if(!error){struct vnode_attr va;VATTR_INIT(&va);VATTR_SET(&va,va_uid,uid);VATTR_SET(&va,va_gid,uid);VATTR_SET(&va,va_mode,0600);error=vnode_setattr(vp,&va,ctx);}
 if(!error)error=VNOP_FSYNC(vp,MNT_WAIT,ctx);
 int close_error=vnode_close(vp,FWRITE,ctx);return error?error:close_error;
}
static int apply66(proc_t p,uint64_t scratch,mount_t mount,vfs_context_t ctx,const char *name,const struct GtsPref66 *set,unsigned count,uint8_t *in,uint8_t *out,uint8_t *verify){
 char path[224],backup[256],backup_new[256],temporary[256];
 int n=snprintf(path,sizeof(path),"/private/var/mobile/Library/Preferences/%s.plist",name);if(n<0||(unsigned)n>=sizeof(path))return EINVAL;
 n=snprintf(backup,sizeof(backup),"%s.unixnu-setup66-backup",path);if(n<0||(unsigned)n>=sizeof(backup))return EINVAL;
 n=snprintf(backup_new,sizeof(backup_new),"%s.unixnu-setup66-backup-new",path);if(n<0||(unsigned)n>=sizeof(backup_new))return EINVAL;
 n=snprintf(temporary,sizeof(temporary),"%s.unixnu-setup66-new",path);if(n<0||(unsigned)n>=sizeof(temporary))return EINVAL;
 size_t size=0;int present=0,error=read66(path,in,&size,&present,mount,ctx);if(error)return error;
 const uint8_t *original=present?in:empty66;size_t original_size=present?size:sizeof(empty66);
 size_t merged=gts_merge_plist66(original,original_size,out,GS_OUTPUT66,set,count);if(!merged)return EFTYPE;if(merged>GS_INPUT66)return EFBIG;
 if(present&&merged==size&&!memcmp(out,in,size))return 0;
 // Preserve the first original (zero-byte backup means the preference did not exist).
 size_t backup_size=0;int backup_present=0;error=read66(backup,verify,&backup_size,&backup_present,mount,ctx);if(error)return error;
 if(!backup_present){error=create66(backup_new,in,present?size:0,0,mount,ctx);if(error)return error;
  error=rename66(p,scratch,backup_new,backup,RENAME_EXCL);if(error){unlink66(p,scratch,backup_new);return error;}
  error=read66(backup,verify,&backup_size,&backup_present,mount,ctx);if(error||!backup_present||backup_size!=(present?size:0)||(size&&present&&memcmp(verify,in,size)))return error?error:EIO;}
 error=create66(temporary,out,merged,501,mount,ctx);if(error)return error;
 if((error=copyout(temporary,scratch,strlen(temporary)+1))||(error=copyout(path,scratch+256,strlen(path)+1))){unlink66(p,scratch,temporary);return error;}
 struct renameatx_np_args args={.fromfd=AT_FDCWD,.from=scratch,.tofd=AT_FDCWD,.to=scratch+256,.flags=0};int32_t result=0;
 error=renameatx_np(p,&args,&result);if(error){unlink66(p,scratch,temporary);return error;}
 size_t checked=0;int exists=0;
 error=read66(path,verify,&checked,&exists,mount,ctx);
 if(error||!exists||checked!=merged||memcmp(verify,out,merged))return error?error:EIO;
 return 0;
}
int gts_setup_policy66(void *process,uint64_t scratch,void *data_mount){
 unsigned enabled=0;if(!PE_parse_boot_argn("gts-skip-setup",&enabled,sizeof(enabled))||enabled!=1)return 0;
 mount_t mount=(mount_t)data_mount;vfs_context_t ctx=vfs_context_current();vnode_t directory=NULLVP;
 if(!mount||(vfs_flags(mount)&MNT_RDONLY))return EROFS;
 int error=vnode_lookup("/private/var/mobile/Library/Preferences",VNODE_LOOKUP_NOFOLLOW,&directory,ctx);
 if(error)return error;int eligible=vnode_vtype(directory)==VDIR&&vnode_mount(directory)==mount;vnode_put(directory);if(!eligible)return EINVAL;
 uint8_t *in=kalloc_data(GS_INPUT66,Z_WAITOK),*out=kalloc_data(GS_OUTPUT66,Z_WAITOK),*verify=kalloc_data(GS_OUTPUT66,Z_WAITOK);
 if(!in||!out||!verify){error=ENOMEM;goto done;}
 error=apply66((proc_t)process,scratch,mount,ctx,"com.apple.purplebuddy",main66,sizeof(main66)/sizeof(main66[0]),in,out,verify);
 printf("GTSSETUP66 preference=purplebuddy status=%d original-backup=preserved\n",error);
 if(!error){error=apply66((proc_t)process,scratch,mount,ctx,"com.apple.purplebuddy.notbackedup",mini66,sizeof(mini66)/sizeof(mini66[0]),in,out,verify);printf("GTSSETUP66 preference=minibuddy status=%d original-backup=preserved\n",error);}
done:
 if(in)kfree_data(in,GS_INPUT66);if(out)kfree_data(out,GS_OUTPUT66);if(verify)kfree_data(verify,GS_OUTPUT66);return error;
}
