// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <IOKit/IOLib.h>
#include <console/serial_protos.h>
#include "ShengGmu.h"
#include "GtsGpuIb97.h"
extern "C" void gts_gpu_cp_quarantine94(ShengGmuDevice *);
extern "C" void gts_gpu_job_start98(ShengGmuDevice *,NativeAdrenoRing *,const GtsCpIo94 *,const GtsGpuView85 *,size_t);
static bool gtsIbAttempted97,gtsIbEnabled97;
static GtsIbResult97 gtsIbResult97;
extern "C" bool gts_gpu_ib_enabled97(void){return gtsIbEnabled97;}
extern "C" unsigned gts_gpu_ib_run97(const GtsCpIo94 *io,NativeAdrenoRing *ring,const GtsGpuView85 *v,size_t n,GtsIbResult97 *r){return gtsIbRun97(io,ring,v,n,r);}
extern "C" void gts_gpu_ib_start97(ShengGmuDevice *d,NativeAdrenoRing *ring,const GtsCpIo94 *io,const GtsGpuView85 *v,size_t n){
 if(gtsIbAttempted97)return;gtsIbAttempted97=true;if(!d || !io || !ring || !v || n!=11)return;
 gtsIbEnabled97=true;
 kprintf("GTSIB97 begin rounds=2 ib-words=11 ib-iova=30008040/30008140 bytes=12288 source=30000040 destination=30004000 NC=1 guarded=1 ZAP=0\n");
 uint64_t begin=io->now(io->cookie);unsigned status=gts_gpu_ib_run97(io,ring,v,n,&gtsIbResult97);auto &r=gtsIbResult97;
 if(!r.elapsed){uint64_t now=io->now(io->cookie);if(now>=begin)r.elapsed=now-begin;}
 kprintf("GTSIB97 status=%u phase=%u rounds=%u words=%u guards=%u command-words=%u marker=%x fence=%u/%u native=%x polls=%u mismatch-word=%x observed=%x elapsed-us=%llu submissions=%u rendering=0\n",status,r.phase,r.rounds,r.words,r.guards,r.command_words,r.marker,r.fence,r.seen,r.native,r.polls,r.mismatch_word,r.observed,r.elapsed,ring->submissions());
 gtsIbEnabled97=false;if(status)gts_gpu_cp_quarantine94(d);
 else gts_gpu_job_start98(d,ring,io,v,n);
}
