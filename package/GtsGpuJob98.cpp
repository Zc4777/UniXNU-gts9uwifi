// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <IOKit/IOLib.h>
#include <console/serial_protos.h>
#include "ShengGmu.h"
#include "GtsGpuJob98.h"
#include "NativeAdrenoSubmit.h"
#include "NativeAdrenoGpuContext.h"
extern "C" NativeAdrenoVm *gts_gpu_owner_vm99(void);
extern "C" void gts_gpu_cp_quarantine94(ShengGmuDevice *);
extern "C" void gts_gpu_abi_start102(ShengGmuDevice *,NativeAdrenoVm *,NativeAdrenoSubmit *,NativeAdrenoRing *,int (*)(void *),void *,const GtsCpIo94 *);
static bool gtsJobAttempted98,gtsJobEnabled98,gtsJobDataHeld98;
static NativeAdrenoSubmit gtsJobSubmit98;
static NativeAdrenoVm *gtsJobVm98;
static uint64_t gtsJobCommand98,gtsJobData98;
static GtsJobResult98 gtsJobResult98;
extern "C" bool gts_gpu_job_enabled98(void){return gtsJobEnabled98;}
static int submit98(void *,uint64_t iova,size_t bytes,uint32_t *fence){
 if(!gtsJobVm98 || gtsJobDataHeld98 || (iova!=0x30008040 && iova!=0x30008140) || bytes!=44)return -1;
 IOReturn status=gtsJobVm98->holdJob(gtsJobData98);if(status)return int(status);gtsJobDataHeld98=true;
 const NativeAdrenoSubmitBuffer ib={gtsJobCommand98,iova,bytes};
 return int(gtsJobSubmit98.submit(&ib,1,1,fence));
}
static int complete98(void *,uint32_t fence){
 if(!gtsJobDataHeld98)return -1;
 IOReturn status=gtsJobSubmit98.wait(fence,nullptr,0);if(status)return int(status);
 status=gtsJobVm98->retireJobAfterCompletion(gtsJobData98);if(!status)gtsJobDataHeld98=false;return int(status);
}
static int state98(void *,unsigned issued,unsigned completed,unsigned outstanding){
 auto s=gtsJobSubmit98.stats();return !gtsJobVm98 || gtsJobVm98->poisoned() || gtsJobSubmit98.poisoned() ||
  s.submissions!=issued || s.completed!=completed || gtsJobSubmit98.outstanding()!=outstanding ||
  s.references_held!=issued || s.references_retired!=completed || unsigned(gtsJobDataHeld98)!=outstanding?-1:0;
}
extern "C" unsigned gts_gpu_job_run98(const GtsCpIo94 *io,const GtsJobBackend98 *b,NativeAdrenoRing *ring,const GtsGpuView85 *v,size_t n,GtsJobResult98 *r){return gtsJobRun98(io,b,ring,v,n,r);}
extern "C" void gts_gpu_job_start98(ShengGmuDevice *d,NativeAdrenoRing *ring,const GtsCpIo94 *io,const GtsGpuView85 *v,size_t n){
 if(gtsJobAttempted98)return;gtsJobAttempted98=true;if(!d || !io || !ring || !v || n!=11)return;
 gtsJobVm98=gts_gpu_owner_vm99();unsigned status=1;
 if(gtsJobVm98 && !gtsJobVm98->poisoned() && gtsJobVm98->objectCount()==11 && gtsJobVm98->asid()==2){
  gtsJobCommand98=gtsJobVm98->handleAt(v[10].iova);gtsJobData98=gtsJobVm98->handleAt(v[9].iova);
  uint64_t ci=0,di=0;size_t cb=0,db=0;unsigned cp=0,dp=0;
  if(gtsJobCommand98 && gtsJobData98 && gtsJobCommand98!=gtsJobData98 &&
   !gtsJobVm98->describe(gtsJobCommand98,&ci,&cb,&cp) && ci==0x30008000 && cb==4096 && cp==3 &&
   !gtsJobVm98->describe(gtsJobData98,&di,&db,&dp) && di==0x30000000 && db==32768 && dp==3 &&
   !gtsJobSubmit98.attach(gtsJobVm98,ring))status=0;
 }
 kprintf("GTSJOB101 owner=board-context87 begin backend=NativeAdrenoSubmit mapped-objects=%lu command-handle=%llu data-handle=%llu framed=BR-only concurrent-binning=off sync=1 userspace=0 ZAP=0\n",gtsJobVm98?gtsJobVm98->objectCount():0,gtsJobCommand98,gtsJobData98);
 uint64_t begin=io->now(io->cookie);gtsJobEnabled98=true;
 const GtsJobBackend98 backend={nullptr,submit98,complete98,state98};
 if(!status)status=gts_gpu_job_run98(io,&backend,ring,v,n,&gtsJobResult98);auto &r=gtsJobResult98;
 if(!r.elapsed){uint64_t now=io->now(io->cookie);if(now>=begin)r.elapsed=now-begin;}
 const auto s=gtsJobSubmit98.stats();
 kprintf("GTSJOB101 status=%u phase=%u rounds=%u words=%u guards=%u command-words=%u marker=%x fence=%u/%u native=%x polls=%u driver=%u/%u refs=%lu/%lu outstanding=%lu data-held=%u mismatch-word=%x observed=%x elapsed-us=%llu submissions=%u rendering=0\n",status,r.phase,r.rounds,r.words,r.guards,r.command_words,r.marker,r.fence,r.seen,r.native,r.polls,s.submissions,s.completed,s.references_held,s.references_retired,gtsJobSubmit98.outstanding(),gtsJobDataHeld98,r.mismatch_word,r.observed,r.elapsed,ring->submissions());
 gtsJobEnabled98=false;if(status)gts_gpu_cp_quarantine94(d);
 else gts_gpu_abi_start102(d,gtsJobVm98,&gtsJobSubmit98,ring,io->healthy,io->cookie,io);
}
