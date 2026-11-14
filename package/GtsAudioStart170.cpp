// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <IOKit/IOLib.h>
#include <kern/thread.h>
#include <pexpert/pexpert.h>
extern "C" bool gts_gpu_worker_finished145(void);
extern "C" void sheng_adsp_probe(void);
extern "C" void sheng_audio_probe(void);
extern "C" void gts_audio_diag172(unsigned);
extern "C" volatile int32_t native_adsp_stats[16],native_audio_stats[16],native_audio_service[8],native_qrtr_stats[16];
// All audio stream-table updates run after GPU bootstrap completes. The
// display/GPU SMR assignment is then stable; UFS has already mounted root.
static IOLock *gtsAppsSmmuLock170;
static bool gtsAudioBootstrapFinished186;
extern "C" bool gts_audio_bootstrap_finished186(void) {
    return __atomic_load_n(&gtsAudioBootstrapFinished186, __ATOMIC_ACQUIRE);
}
extern "C" bool sm8550_apps_smmu_lock(void) {if(!gtsAppsSmmuLock170)return false;IOLockLock(gtsAppsSmmuLock170);return true;}
extern "C" void sm8550_apps_smmu_unlock(void) {IOLockUnlock(gtsAppsSmmuLock170);}
static void gtsAudioThread170(void *,wait_result_t) {
    for(unsigned i=0;i<120 && !gts_gpu_worker_finished145();++i)IOSleep(500);
    if(!gts_gpu_worker_finished145()){kprintf("GTSAUDIO170 skipped=gpu-bootstrap-busy\n");return;}
    unsigned dsp=2;PE_parse_boot_argn("adsp",&dsp,sizeof(dsp));
    gtsAppsSmmuLock170=IOLockAlloc();if(!gtsAppsSmmuLock170)return;
    if (dsp) { sheng_adsp_probe(); sheng_audio_probe(); }
    __atomic_store_n(&gtsAudioBootstrapFinished186, true, __ATOMIC_RELEASE);
    if (!dsp) return;
    for(unsigned i=0;i<120;++i){IOSleep(5000);kprintf("GTSAUDIO170 sample=%u dsp=%d/%d glink=%x qrtr=%d audio=%d amps=%x lock=%x errors=%x service=%d opens=%d requests=%d\n",i+1,native_adsp_stats[0],native_adsp_stats[1],native_adsp_stats[11],native_qrtr_stats[0],native_audio_stats[0],native_audio_stats[6],native_audio_stats[7],native_audio_stats[8],native_audio_service[0],native_audio_service[1],native_audio_service[3]);gts_audio_diag172(i+1);}
}
extern "C" void gts_audio_start170(void) {
    thread_t thread=THREAD_NULL;if(kernel_thread_start(gtsAudioThread170,nullptr,&thread)==KERN_SUCCESS)thread_deallocate(thread);
}
