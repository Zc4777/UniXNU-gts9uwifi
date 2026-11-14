// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <IOKit/IOLib.h>
#include <console/serial_protos.h>
#include "ShengGmu.h"
#include "GtsGpuCopy95.h"
extern "C" void gts_gpu_cp_quarantine94(ShengGmuDevice *);
extern "C" void gts_gpu_copy_start96(ShengGmuDevice *,NativeAdrenoRing *,const GtsCpIo94 *,const GtsGpuView85 *,size_t);
static bool gtsCopyAttempted95,gtsCopyEnabled95;
static GtsCopyResult95 gtsCopyResult95;
extern "C" bool gts_gpu_copy_enabled95(void){return gtsCopyEnabled95;}
extern "C" unsigned gts_gpu_copy_run95(const GtsCpIo94 *io,NativeAdrenoRing *ring,const GtsGpuView85 *v,size_t n,GtsCopyResult95 *r){return gtsCopyRun95(io,ring,v,n,r);}
extern "C" void gts_gpu_copy_start95(ShengGmuDevice *d,NativeAdrenoRing *ring,const GtsCpIo94 *io,const GtsGpuView85 *v,size_t n){
 if(gtsCopyAttempted95)return;gtsCopyAttempted95=true;if(!d || !io || !ring || !v || n!=11)return;
 gtsCopyEnabled95=true;
 kprintf("GTSCOPY95 begin rounds=2 dwords=480 bytes=1920 source=302040 destination=302800 NC=1 guarded=1 ZAP=0\n");
 uint64_t begin=io->now(io->cookie);unsigned status=gts_gpu_copy_run95(io,ring,v,n,&gtsCopyResult95);auto &r=gtsCopyResult95;
 if(!r.elapsed){uint64_t now=io->now(io->cookie);if(now>=begin)r.elapsed=now-begin;}
 kprintf("GTSCOPY95 status=%u phase=%u rounds=%u words=%u guards=%u fence=%u/%u native=%x polls=%u mismatch-word=%x observed=%x elapsed-us=%llu submissions=%u rendering=0\n",status,r.phase,r.rounds,r.words,r.guards,r.fence,r.seen,r.native,r.polls,r.mismatch_word,r.observed,r.elapsed,ring->submissions());
 gtsCopyEnabled95=false;
 if(status)gts_gpu_cp_quarantine94(d);
 else gts_gpu_copy_start96(d,ring,io,v,n);
}
