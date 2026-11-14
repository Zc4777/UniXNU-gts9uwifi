// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <IOKit/IOLib.h>
#include <console/serial_protos.h>
#include "ShengGmu.h"
#include "GtsGpuCopy96.h"
extern "C" void gts_gpu_cp_quarantine94(ShengGmuDevice *);
extern "C" void gts_gpu_ib_start97(ShengGmuDevice *,NativeAdrenoRing *,const GtsCpIo94 *,const GtsGpuView85 *,size_t);
static bool gtsCopyAttempted96,gtsCopyEnabled96;
static GtsCopyResult96 gtsCopyResult96;
extern "C" bool gts_gpu_copy_enabled96(void){return gtsCopyEnabled96;}
extern "C" unsigned gts_gpu_copy_run96(const GtsCpIo94 *io,NativeAdrenoRing *ring,const GtsGpuView85 *v,size_t n,GtsCopyResult96 *r){return gtsCopyRun96(io,ring,v,n,r);}
extern "C" void gts_gpu_copy_start96(ShengGmuDevice *d,NativeAdrenoRing *ring,const GtsCpIo94 *io,const GtsGpuView85 *v,size_t n){
 if(gtsCopyAttempted96)return;gtsCopyAttempted96=true;if(!d || !io || !ring || !v || n!=11)return;
 gtsCopyEnabled96=true;
 kprintf("GTSCOPY96 begin rounds=2 dwords=3072 bytes=12288 source=30000040 destination=30004000 NC=1 guarded=1 ZAP=0\n");
 uint64_t begin=io->now(io->cookie);unsigned status=gts_gpu_copy_run96(io,ring,v,n,&gtsCopyResult96);auto &r=gtsCopyResult96;
 if(!r.elapsed){uint64_t now=io->now(io->cookie);if(now>=begin)r.elapsed=now-begin;}
 kprintf("GTSCOPY96 status=%u phase=%u rounds=%u words=%u guards=%u fence=%u/%u native=%x polls=%u mismatch-word=%x observed=%x elapsed-us=%llu submissions=%u rendering=0\n",status,r.phase,r.rounds,r.words,r.guards,r.fence,r.seen,r.native,r.polls,r.mismatch_word,r.observed,r.elapsed,ring->submissions());
 gtsCopyEnabled96=false;
 if(status)gts_gpu_cp_quarantine94(d);
 else gts_gpu_ib_start97(d,ring,io,v,n);
}
