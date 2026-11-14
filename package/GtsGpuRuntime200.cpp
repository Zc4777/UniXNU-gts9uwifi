// SPDX-License-Identifier: BSD-2-Clause-Patent
// Full upstream A740 runtime wiring for the Samsung SM-X910. GMU firmware,
// rails, clocks, PAS authentication and memory ownership remain board inputs.
#include <IOKit/IOLib.h>
#include <console/serial_protos.h>
#include <mach/mach_time.h>
#include <kern/thread.h>
#include <pexpert/pexpert.h>
#include "ShengGmu.h"
#include "NativeAdrenoGpuContext.h"
#include "NativeAdrenoSubmit.h"
#include "NativeAdrenoCpInit.h"
#include "NativeAdrenoA740HwInit.h"
#include "AdrenoPM4.h"
extern "C" void native_adreno_gpu_interrupt(uint32_t);
extern "C" bool gts_gpu_dcvs_rearm201(ShengGmuDevice *);
extern "C" void native_adreno_set_restart(NativeAdrenoRestart,void *);
extern "C" IOReturn armcpu_spi_attach(uint32_t,bool,void (*)(void *),void *,uint32_t *,uint64_t *);
extern "C" {volatile uint32_t gts_gpu_runtime200[12];uint32_t native_gpu_restart[4];}
extern "C" {
extern volatile uint32_t native_adreno_stall[2+NativeAdrenoRingStallWords];
extern volatile uint32_t native_adreno_stall_mem[59],native_adreno_stall_ring[10];
extern volatile uint32_t native_adreno_stall_hang;
}
namespace {
ShengGmuDevice *device200;
NativeAdrenoGpuContext *context200;
NativeAdrenoRing low200;
bool irq200,zap200;
unsigned ioError200;
volatile bool active200;
volatile uint32_t irqCount200,empty200;
uint32_t gpuRd(uint32_t reg) {
 uint32_t value=0;
 if(!device200 || device200->io.read32(device200->io.cookie,ShengGmuGpu,size_t(reg)*4,&value))++ioError200;
 return value;
}
void gpuWr(uint32_t reg,uint32_t value) {
 if(!device200 || device200->io.write32(device200->io.cookie,ShengGmuGpu,size_t(reg)*4,value))++ioError200;
}
void gpuWr64(uint32_t reg,uint64_t value){gpuWr(reg,uint32_t(value));gpuWr(reg+1,uint32_t(value>>32));}
void gmuWr(uint32_t dword,uint32_t value) {
 if(dword*4<0x6a000 || !device200 || device200->io.write32(device200->io.cookie,ShengGmuCore,size_t(dword)*4-0x6a000,value))++ioError200;
}
bool gxOn() {
 uint32_t value=3;
 return device200 && !device200->io.read32(device200->io.cookie,ShengGmuCore,0x1f8d0*4-0x6a000,&value) && !(value&3);
}
int ringWrite(void *,uint32_t reg,uint32_t value) {
 return !device200 || reg>=0x10000 ? -1 : device200->io.write32(device200->io.cookie,ShengGmuGpu,size_t(reg)*4,value);
}
int ringRead(void *,uint32_t reg,uint32_t *value) {
 return !device200 || !value || reg>=0x10000 ? -1 : device200->io.read32(device200->io.cookie,ShengGmuGpu,size_t(reg)*4,value);
}
int ringBarrier(void *){__asm__ volatile("dsb sy":::"memory");return 0;}
int ringPublish(void *,const volatile uint32_t *,size_t){return ringBarrier(nullptr);}
int ringAcquire(void *,volatile uint32_t *,size_t){return ringBarrier(nullptr);}
uint64_t ringNow(void *){uint64_t ns=0;absolutetime_to_nanoseconds(mach_absolute_time(),&ns);return ns/1000;}
int gmuWrAt(void *,uint32_t reg,uint32_t value) {
 return !device200 || reg*4<0x6a000 ? -1 : device200->io.write32(device200->io.cookie,ShengGmuCore,size_t(reg)*4-0x6a000,value);
}
int preemptWrite(void *,uint32_t reg,uint32_t value) {
 for(unsigned i=0;i<200;++i) {
  if(ringWrite(nullptr,reg,value))return -1;
  ringBarrier(nullptr);uint32_t dropped=0;
  if(device200->io.read32(device200->io.cookie,ShengGmuCore,0x23b13*4-0x6a000,&dropped))return -1;
  if(!(dropped&2))return 0;
  IODelay(10);
 }
 return -1;
}
void gpuIrq200(void *) {
 const uint32_t status=gpuRd(A740_RBBM_INT_0_STATUS);
 if(status)gpuWr(A740_RBBM_INT_CLEAR_CMD,status);
 irqCount200=irqCount200+1;empty200=status?0:empty200+1;
 gts_gpu_runtime200[6]=irqCount200;gts_gpu_runtime200[7]=status;
 if(empty200>10000)gpuWr(A740_RBBM_INT_0_MASK,0);
 native_adreno_gpu_interrupt(status);
}
IOReturn writeTable200(void *cookie,uint64_t table){return static_cast<NativeAdrenoGpuContext *>(cookie)->writeTtbr0(table);}
void gpuHwInit() {
    gpuWr(A740_GBIF_HALT, 0); (void)gpuRd(A740_GBIF_HALT);
    gpuWr(A740_RBBM_GBIF_HALT, 0); (void)gpuRd(A740_RBBM_GBIF_HALT);
    gpuWr(A740_RBBM_SECVID_TSB_CNTL, 0);
    gpuWr64(A740_RBBM_SECVID_TSB_TRUSTED_BASE, 0);
    gpuWr(A740_RBBM_SECVID_TSB_TRUSTED_SIZE, 0);
    // a6xx_set_hwcg(true): gmu_cgc_mode 0x00020202, cgc delay 0x10111, hyst 0x5555, then the table unless already on.
    gmuWr(A740_GPU_GMU_AO_GMU_CGC_MODE_CNTL, 0x00020202);
    gmuWr(A740_GPU_GMU_AO_GMU_CGC_DELAY_CNTL, 0x10111);
    gmuWr(A740_GPU_GMU_AO_GMU_CGC_HYST_CNTL, 0x5555);
    if (gpuRd(A740_RBBM_CLOCK_CNTL) != 0x8aa8aa82) {
        for (unsigned i = 0; i < NATIVE_ADRENO_A740_HWCG_COUNT; ++i) gpuWr(NativeAdrenoA740Hwcg[i][0], NativeAdrenoA740Hwcg[i][1]);
        gpuWr(A740_RBBM_CLOCK_CNTL, 0x8aa8aa82);
    }
    gpuWr(A740_RBBM_GBIF_CLIENT_QOS_CNTL, 0x2120212);
    gpuWr(A740_UCHE_GBIF_GX_CONFIG, 0x10240e0);
    gpuWr(A740_RBBM_PERFCTR_GPU_BUSY_MASKED, 0xffffffff);
    gpuWr64(A740_UCHE_TRAP_BASE, 0x1fffffffff000ull);
    gpuWr64(A740_UCHE_WRITE_THRU_BASE, 0x1fffffffff000ull);
    gpuWr64(A740_UCHE_GMEM_RANGE_MIN, 0x1000000);                    // a740 family: SZ_16M
    gpuWr64(A740_UCHE_GMEM_RANGE_MAX, 0x1000000 + 3 * 0x100000 - 1);  // gmem 3 MiB
    gpuWr(A740_UCHE_CACHE_WAYS, 1u << 23);
    gpuWr(A740_CP_AHB_CNTL, 0x1);
    gpuWr(A740_RBBM_PERFCTR_CNTL, 0x1);
    gpuWr(A740_RBBM_INTERFACE_HANG_INT_CNTL, (1u << 30) | 0xcfffff);
    gpuWr(A740_UCHE_CLIENT_PF, (1u << 7) | 0x1);
    // a6xx_set_cp_protect: ACCESS_PROT_EN | ACCESS_FAULT_ON_VIOL_EN | LAST_SPAN_INF_RANGE, then a730_protect.
    gpuWr(A740_CP_PROTECT_CNTL, (1u << 0) | (1u << 1) | (1u << 3));
    for (unsigned i = 0; i < NATIVE_ADRENO_A740_PROTECT_COUNT; ++i)
        gpuWr(A740_CP_PROTECT + NativeAdrenoA740Protect[i][0], NativeAdrenoA740Protect[i][1]);
    gpuWr(A740_UCHE_CMDQ_CONFIG, (6u << 16) | (6u << 12) | (9u << 8) | (1u << 3) | (1u << 2) | 2u);
    // hw_apriv: A7XX_BR_APRIVMASK (ICACHE|RBFETCH|RBPRIVLEVEL|RBRPWB|CDREAD|CDWRITE) and A7XX_APRIV_MASK.
    gpuWr(A740_CP_APRIV_CNTL, 0x6f);
    gpuWr(A740_CP_BV_APRIV_CNTL, 0x0f);
    gpuWr(A740_CP_LPAC_APRIV_CNTL, 0x0f);
    gpuWr(A740_RB_CMP_DBG_ECO_CNTL, gpuRd(A740_RB_CMP_DBG_ECO_CNTL) | (1u << 11));
    // a6xx_set_ubwc_config, sm8550_data: UBWC 4.0 encoder, swizzle levels 2+3, highest bank bit 16 (hbb_lo 3, hbb_hi 0),
    // AMSBC on (>= 3.0), rgb565 predicator on (>= 4.0), min_acc_len_64b off, ubwc_mode off, uavflagprd_inv 2,
    // macrotile mode on.
    gpuWr(A740_RB_NC_MODE_CNTL, (1u << 11) | (1u << 4) | (3u << 1));
    gpuWr(A740_TPL1_NC_MODE_CNTL, 3u << 1);
    gpuWr(A740_SP_NC_MODE_CNTL, (2u << 4) | (3u << 1));
    for (uint32_t pipe = 1; pipe <= 2; ++pipe) {   // PIPE_BR, PIPE_BV
        gpuWr(A740_CP_APERTURE_CNTL_HOST, pipe << 12);
        gpuWr(A740_GRAS_NC_MODE_CNTL, 3u << 5);
    }
    gpuWr(A740_CP_APERTURE_CNTL_HOST, 0);           // PIPE_NONE
    gpuWr(A740_UCHE_MODE_CNTL, 3u << 21);
    gpuWr(A740_RBBM_NC_MODE_CNTL, 1);
    // A7XX_INT_MASK: bits 1,6,7,8,9,15,17,20,22,23,24,25,28,29. Nothing services the GPU interrupt yet; status is polled.
    gpuWr(A740_RBBM_INT_0_MASK, irq200 ? 0x33d283c2 : 0);
    gpuWr64(A740_CP_SQE_INSTR_BASE, context200->buffer(0).bytes() ? GpuSqeIova : 0);
}

IOReturn gpuRestart(void *, NativeAdrenoRing *ring, uint32_t completed) {
    ioError200=0;
    if(native_gpu_restart[0]) {
        kprintf("GTSSTALL203 hang=%u fence=%u waited=%u wait-ring=%u loaded=%u switch=%u pending=%u/%u age-us=%u/%u maps=%u/%u/%u/%u\n",
            native_adreno_stall_hang,native_adreno_stall[0],native_adreno_stall_ring[1],
            native_adreno_stall_ring[2],native_adreno_stall_ring[3],native_adreno_stall_ring[4],
            native_adreno_stall_ring[5],native_adreno_stall_ring[6],native_adreno_stall_ring[8],native_adreno_stall_ring[9],
            native_adreno_stall_mem[55],native_adreno_stall_mem[56],native_adreno_stall_mem[57],native_adreno_stall_mem[58]);
        for(unsigned first=0;first<NativeAdrenoRingStallWords;first+=4) {
            uint32_t words[4]={};for(unsigned i=0;i<4 && first+i<NativeAdrenoRingStallWords;++i)words[i]=native_adreno_stall[2+first+i];
            kprintf("GTSCP203 first=%u words=%x/%x/%x/%x\n",first,words[0],words[1],words[2],words[3]);
        }
    }
    uint32_t *r = native_gpu_restart;
    r[0] = r[0] + 1;
    auto fail = [&](uint32_t step, IOReturn status) {r[1] = step; r[2] = uint32_t(status); return status ? status : kIOReturnIOError;};
    if (!ring) return fail(1, kIOReturnBadArgument);
    if (gxOn()) gpuWr(A740_CP_SQE_CNTL, 3);
    // spin_until is bounded by ADRENO_IDLE_TIMEOUT (1 s); a GBIF register read is well under a microsecond, so 1000000 reads stay inside it.
    IOReturn status = ring->busHalt(true, 1000000);
    if (status) return fail(2, status);
    gpuWr(A740_RBBM_SW_RESET_CMD, 1); (void)gpuRd(A740_RBBM_SW_RESET_CMD); IODelay(1);
    IODelay(100);
    gpuWr(A740_RBBM_SW_RESET_CMD, 0); (void)gpuRd(A740_RBBM_SW_RESET_CMD); IODelay(1);
    r[3] = gpuRd(A740_RBBM_STATUS);
    gpuHwInit();
    if(!gts_gpu_dcvs_rearm201(device200))return fail(8,kIOReturnIOError);
    status = ring->restart(completed);
    if (status) return fail(3, status);
    gpuWr64(A740_CP_BV_RB_RPTR_ADDR, GpuMemptrsIova + 8);
    gpuWr(A740_CP_SQE_CNTL, 1);
    // The power-up list stays as a7xx_patch_pwrup_reglist wrote it at bring-up (pwrup_reglist_emitted).
    const NativeAdrenoRingIo rio{nullptr, ringWrite, ringRead, ringBarrier, nullptr, nullptr};
    const NativeAdrenoCpInitConfig config{GpuSqeIova, GpuPwrupIova, 1};
    const NativeAdrenoRingClock clock{nullptr, ringNow, nullptr};
    NativeAdrenoCpInit init;
    uint32_t fence = 0;
    status = init.run(&rio, ring, &config, &fence, false);
    if (status) return fail(4, status);
    status = ring->idle(&clock, 1000000);
    if (status) return fail(5, status);
    if (zap200) {
        uint32_t words[2] = {};
        if (AdrenoPM4Type7(0x66, 1, &words[0]) != AdrenoPM4Success) return fail(6, kIOReturnInternalError);
        status = ring->submitUnfenced(words, 2);
        if (!status) status = ring->idle(&clock, 1000000);
        if (status) return fail(6, status);
    }
    if(ioError200)return fail(7,kIOReturnIOError);
    kprintf("GTSUP200 restart=%u completed=%u status=0 rbbm=%x\n",r[0],completed,r[3]);
    r[1] = 0; r[2] = 0;
    return kIOReturnSuccess;
}
} // namespace
extern "C" bool gts_gpu_runtime_active200(void){return __atomic_load_n(&active200,__ATOMIC_ACQUIRE);}
extern "C" void gts_gpu_runtime_bind200(ShengGmuDevice *device){device200=device;}
extern "C" IOReturn gts_gpu_runtime_install200(NativeAdrenoGpuContext *context,NativeAdrenoSubmit *submit,NativeAdrenoRing *high)
{
 if(!device200 || !context || !submit || !high || !gxOn() || submit->outstanding() || high->outstanding())return kIOReturnNotReady;
 context200=context;zap200=true;ioError200=0;
 // Only after the Samsung PAS and child rendering checks have completed may
 // runtime register operations replace the fixed bootstrap packet whitelist.
 __atomic_store_n(&active200,true,__ATOMIC_RELEASE);
 uint32_t readback=0;uint64_t router=0;
 const IOReturn interrupt=armcpu_spi_attach(332,false,gpuIrq200,nullptr,&readback,&router);
 irq200=!interrupt;gts_gpu_runtime200[4]=interrupt;gts_gpu_runtime200[5]=readback;
 // The reference's complete hw_init, ring restart and CP initialization: no
 // synthetic fence completion or mere clearing of an access fault.
 IOReturn status=gpuRestart(nullptr,high,high->lastSubmitted());
 if(status){gts_gpu_runtime200[0]=1;gts_gpu_runtime200[1]=status;return status;}
 const NativeAdrenoRingIo io={nullptr,ringWrite,ringRead,ringBarrier,nullptr,nullptr};
 const NativeAdrenoRingCache cache={nullptr,ringPublish,ringAcquire};
 const auto &low=context->buffer(9);const auto &fence=context->buffer(10);
 status=low200.attachSecondary(&io,&cache,low.mapping(),low.bytes(),GpuRing1Iova,fence.mapping(),fence.bytes(),GpuMemptrs1Iova);
 if(!status)status=high->setPreempt(GpuPreemptRecordIova,GpuPreemptSmmuIova,GpuMemptrsIova+8);
 if(!status)status=low200.setPreempt(GpuPreemptRecord1Iova,GpuPreemptSmmu1Iova,GpuMemptrs1Iova+8);
 if(!status)status=submit->setTableSwitching(2,writeTable200,context);
 unsigned mode=2;PE_parse_boot_argn("gpu-preempt",&mode,sizeof(mode));
 if(!status && mode) {
  NativeAdrenoSubmit::PreemptSetup setup{};
  setup.io={nullptr,preemptWrite,ringRead,ringBarrier,nullptr,gmuWrAt};
  setup.pages.record[0]=GpuPreemptRecordIova;setup.pages.record[1]=GpuPreemptRecord1Iova;
  setup.pages.smmu_info[0]=GpuPreemptSmmuIova;setup.pages.smmu_info[1]=GpuPreemptSmmu1Iova;
  setup.pages.record_cpu[0]=static_cast<uint8_t *>(context->buffer(5).mapping());
  setup.pages.record_cpu[1]=static_cast<uint8_t *>(context->buffer(6).mapping());
  setup.pages.smmu_cpu[0]=static_cast<uint8_t *>(context->buffer(7).mapping());
  setup.pages.smmu_cpu[1]=static_cast<uint8_t *>(context->buffer(8).mapping());
  setup.now=ringNow;setup.mode=mode==1?1:2;
  status=submit->setPreemption(high,&low200,setup,true);
 }
 high->setTimeline(true);low200.setTimeline(true);
 gts_gpu_runtime200[0]=status?2:3;gts_gpu_runtime200[1]=status;
 gts_gpu_runtime200[2]=submit->tableMode();gts_gpu_runtime200[3]=submit->preemptionMode();
 if(status)return status;
 native_adreno_set_restart(gpuRestart,nullptr);
 kprintf("GTSUP200 ready=1 kernel=54b41b8 table-mode=%u rings=%u preempt=%u irq=%x irq-id=332 hwcg=1 recovery=1 status=%x\n",
         submit->tableMode(),submit->preemption()?2:1,submit->preemptionMode(),interrupt,status);
 return kIOReturnSuccess;
}
