from pathlib import Path
import shutil

workspace = Path(__file__).resolve().parents[1]
out = workspace / 'work/gpu200'
board = Path.home() / 'unixnu-work/UniXNU-gts9uwifi'
reference = (out / 'refs/GpuPowerProbe.cpp').read_text()
hw = reference[reference.index('void gpuHwInit() {'):reference.index('// The GPU restart after a hang')]
hw = hw.replace('gGpuBuffers[0].iova', 'context200->buffer(0).bytes() ? GpuSqeIova : 0')
# Keep interrupts masked until this Samsung GPU's level source is attached.
hw = hw.replace('gpuWr(A740_RBBM_INT_0_MASK, 0x33d283c2);',
    'gpuWr(A740_RBBM_INT_0_MASK, irq200 ? 0x33d283c2 : 0);')
restart = reference[reference.index('IOReturn gpuRestart(void *,'):reference.index('\nvoid gpuStart()', reference.index('IOReturn gpuRestart(void *,'))]
restart = restart.replace('gGpuBuffers[2].iova', 'GpuMemptrsIova').replace('gGpuBuffers[0].iova', 'GpuSqeIova').replace('gGpuBuffers[3].iova', 'GpuPwrupIova')
restart = restart.replace('if (native_gpu_zap[0] == 9)', 'if (zap200)')
restart = restart.replace('IOReturn gpuRestart(void *, NativeAdrenoRing *ring, uint32_t completed) {',
    'IOReturn gpuRestart(void *, NativeAdrenoRing *ring, uint32_t completed) {\n    ioError200=0;')
restart = restart.replace('    r[1] = 0; r[2] = 0;', '''    if(ioError200)return fail(7,kIOReturnIOError);
    kprintf("GTSUP200 restart=%u completed=%u status=0 rbbm=%x\\n",r[0],completed,r[3]);
    r[1] = 0; r[2] = 0;''')
source = '''// SPDX-License-Identifier: BSD-2-Clause-Patent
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
extern "C" void native_adreno_set_restart(NativeAdrenoRestart,void *);
extern "C" IOReturn armcpu_spi_attach(uint32_t,bool,void (*)(void *),void *,uint32_t *,uint64_t *);
extern "C" {volatile uint32_t gts_gpu_runtime200[12];uint32_t native_gpu_restart[4];}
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
'''
source += hw + '\n' + restart + '''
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
 kprintf("GTSUP200 ready=1 kernel=54b41b8 table-mode=%u rings=%u preempt=%u irq=%x irq-id=332 hwcg=1 recovery=1 status=%x\\n",
         submit->tableMode(),submit->preemption()?2:1,submit->preemptionMode(),interrupt,status);
 return kIOReturnSuccess;
}
'''
(board / 'package/GtsGpuRuntime200.cpp').write_text(source)
(out / 'sources/GtsGpuRuntime200.cpp').write_text(source)

gate = board / 'package/GtsGpuUserGate113.h'
text = (out / 'before200/board/package/GtsGpuUserGate113.h').read_text()
point = 'extern "C" void gts_gpu_user_enable113(void){'
start = text.index(point);end = text.index('\n}\n', start) + 2
function = text[start:end]
function = function.replace(' __atomic_store_n(&gtsUserEnabled113,valid,__ATOMIC_RELEASE);', ''' IOLockUnlock(g.lock);
 if(valid)valid=!gts_gpu_runtime_install200(g.context,g.submit,g.ring);
 IOLockLock(g.lock);
 __atomic_store_n(&gtsUserEnabled113,valid,__ATOMIC_RELEASE);''')
text = text[:start] + 'extern "C" IOReturn gts_gpu_runtime_install200(NativeAdrenoGpuContext *,NativeAdrenoSubmit *,NativeAdrenoRing *);\n' + function + text[end:]
gate.write_text(text)

path = board / 'package/GtsGpuPublish104.cpp'
text = (out / 'before200/board/package/GtsGpuPublish104.cpp').read_text()
text = text.replace('static bool gtsPublishAttempted104;', 'extern "C" void gts_gpu_runtime_bind200(ShengGmuDevice *);\nstatic bool gtsPublishAttempted104;')
text = text.replace(' if(gtsPublishAttempted104)return;', ' gts_gpu_runtime_bind200(d);\n if(gtsPublishAttempted104)return;')
path.write_text(text)

path = board / 'package/GtsGpuContext85.cpp'
text = (out / 'before200/board/package/GtsGpuContext85.cpp').read_text()
text = text.replace('static int gtsGpuHealth85(void *){', 'extern "C" bool gts_gpu_runtime_active200(void);\nstatic int gtsGpuHealth85(void *){')
text = text.replace(' return gtsGpuSmmu85 && (gtsGpuSmmu85[0x48/4]', ' if(gts_gpu_runtime_active200())return 0; // latched GPU faults belong to upstream hangcheck/recovery\n return gtsGpuSmmu85 && (gtsGpuSmmu85[0x48/4]')
path.write_text(text)
path = board / 'package/GtsGpuPolicy85.h'
text = (out / 'before200/board/package/GtsGpuPolicy85.h').read_text()
text = text.replace('o==0x1000 ||', 'o==0x48 || o==0x1000 ||')
path.write_text(text)
path = board / 'package/GtsGpuRing93.cpp'
text = (out / 'before200/board/package/GtsGpuRing93.cpp').read_text()
text = text.replace('extern "C" bool gts_gpu_user_enabled113(void);', 'extern "C" bool gts_gpu_user_enabled113(void);\nextern "C" bool gts_gpu_runtime_active200(void);')
needle = ' if(healthy93(nullptr))return -1;bool allowed=false;'
assert text.count(needle) == 1
text = text.replace(needle, ''' if(gts_gpu_runtime_active200())return reg<0x10000?gtsRingDevice93->io.write32(gtsRingDevice93->io.cookie,ShengGmuGpu,size_t(reg)*4,v):-1;
 if(healthy93(nullptr))return -1;bool allowed=false;''')
text = text.replace('if(!v || reg>=0x10000 || healthy93(nullptr))return -1;',
    'if(!v || reg>=0x10000 || (!gts_gpu_runtime_active200() && healthy93(nullptr)))return -1;')
text = text.replace('return healthy93(nullptr);}',
    'return gts_gpu_runtime_active200()?0:healthy93(nullptr);}')
path.write_text(text)

script = board / 'scripts/build-gts-gmu-context72.py'
text = script.read_text()
needle = "ROOT/'kits/gts9uwifi/GtsGpuRing93.cpp',"
assert text.count(needle) == 1
runtime_entry = "ROOT/'kits/gts9uwifi/GtsGpuRuntime200.cpp',"
text = text.replace(runtime_entry, '')
text = text.replace(needle, needle + runtime_entry)
script.write_text(text)

# Read the renamed upstream boot arguments while preserving the stable entries.
cpu = Path.home() / 'unixnu-work/tools/gts-upstream200/ArmCpu/ArmCpu.cpp'
text = cpu.read_text().replace('PE_parse_boot_argn ("smp", &smp, sizeof (smp));',
    'if(!PE_parse_boot_argn ("smp", &smp, sizeof (smp)))PE_parse_boot_argn ("sheng-smp", &smp, sizeof (smp));')
text = text.replace('PE_parse_boot_argn ("smp-gic", &remote, sizeof (remote));',
    'if(!PE_parse_boot_argn ("smp-gic", &remote, sizeof (remote)))PE_parse_boot_argn ("sheng-smp-gic", &remote, sizeof (remote));')
cpu.write_text(text)
display = Path.home() / 'unixnu-work/tools/gts-upstream200/GopFramebuffer/NativeLegacyDisplay.cpp'
text = display.read_text().replace('PE_parse_boot_argn("vsync",&hz,sizeof(hz));',
    'if(!PE_parse_boot_argn("vsync",&hz,sizeof(hz)))PE_parse_boot_argn("sheng-vsync",&hz,sizeof(hz));')
display.write_text(text)
dma = board / 'package/GtsWifiDma178.cpp'
text = dma.read_text().replace('IOBufferMemoryDescriptor *arena,*pool;', 'IOBufferMemoryDescriptor *arena;')
text = text.replace(' pool = newPool;', ' (void)newPool; // The table arena is retained by its published descriptors.')
dma.write_text(text)
print('Staged200 upstream hardware recovery, CP table switch, dual rings, GPU IRQ fence wakes and clock gating', flush=True)
