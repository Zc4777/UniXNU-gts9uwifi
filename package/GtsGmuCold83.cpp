// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <IOKit/IODeviceMemory.h>
#include <IOKit/IOLib.h>
#include <console/serial_protos.h>
#include <mach/mach_time.h>
#include "ShengGmu.h"
#include "GtsGmuShared75.h"
#include "GtsGmuValidated76.h"
#include "GtsSmmuFault77.h"
#include "NativeAdrenoSha256.h"
#include "GtsGmuCold83Platform.h"
extern "C" const AdrenoHfiStartupConfig *gts_gmu_startup_config83(void);
extern "C" void gts_gmu_gx_start84(ShengGmuDevice *);
static IOMemoryMap *gtsColdMaps83[6];
static volatile uint32_t *gtsColdVa83[6];
static GtsGmuCpuPayload75 gtsColdPayloads83[5];
static ShengGmuDevice gtsColdDevice83;
static ShengGmuConfig gtsColdConfig83;
static ShengGmuStartupResult gtsColdResult83;
static bool gtsColdAttempted83,gtsColdFaultLogged83;
static int coldFault83(){
 auto p=gtsColdVa83[5];if(!p)return -1;__asm__ volatile("dsb sy":::"memory");
 uint32_t gfsr=p[0x48/4],fsr=p[(0x21000+0x58)/4],smr=p[0x808/4],route=p[0xc08/4],enabled=p[0x21000/4];
 __asm__ volatile("dsb sy":::"memory");
 if(gfsr || gtsSmmuFaults77(fsr) || smr!=0x80000005 || route!=1 || !(enabled&1)){
  if(!gtsColdFaultLogged83){gtsColdFaultLogged83=true;kprintf("GTSCOLD83 smmu-fault gfsr=%x fsr=%x smr=%x route=%x enabled=%x\n",gfsr,fsr,smr,route,enabled);}return -1;
 }return 0;
}
static bool fits83(unsigned w,size_t o){return w<5 && !(o&3) && o<=sheng_gmu_window_bytes[w]-4 && gtsColdVa83[w];}
static int coldRead83(void *,unsigned w,size_t o,uint32_t *v){
 const size_t reset=REG_GMU_CM3_SYSRESET*4-SHENG_GMU_CORE_GPU_DELTA;
 if(!v || !fits83(w,o) || ((w || o!=reset) && coldFault83()))return -1;
 __asm__ volatile("dsb sy":::"memory");*v=gtsColdVa83[w][o/4];__asm__ volatile("dsb sy":::"memory");return 0;
}
static int coldWrite83(void *,unsigned w,size_t o,uint32_t v){
 const size_t reset=REG_GMU_CM3_SYSRESET*4-SHENG_GMU_CORE_GPU_DELTA;
 if(!fits83(w,o) || (!(w==0 && o==reset && v==1) && coldFault83()))return -1;
 if(w==0 && o==reset)kprintf("GTSCOLD83 cm3-reset-write=%u\n",v);
 gtsColdVa83[w][o/4]=v;__asm__ volatile("dsb sy":::"memory");return 0;
}
static int coldBarrier83(void *){__asm__ volatile("dsb sy":::"memory");return 0;}
static int coldSha83(void *,const void *bytes,size_t n,uint8_t digest[32]){if(!bytes || !n || !digest)return -1;NativeAdrenoSha256::hash(static_cast<const uint8_t *>(bytes),n,digest);return 0;}
static int coldNow83(void *,uint64_t *v){uint64_t ns=0;absolutetime_to_nanoseconds(mach_absolute_time(),&ns);*v=ns/1000;return 0;}
static int coldWait83(void *,unsigned us){IODelay(us);return coldFault83();}
extern "C" void gts_gmu_cold_start83(void){
 if(gtsColdAttempted83)return;gtsColdAttempted83=true;
 const auto firmware=gts_gmu_validated76();const auto startup=gts_gmu_startup_config83();
 IOReturn cache=gts_gmu_cpu_payloads75(gtsColdPayloads83);
 if(!firmware || !startup || cache || startup->acd_count || startup->enable_ifpc){kprintf("GTSCOLD83 refused=inputs cache=%x\n",cache);return;}
 for(unsigned w=0;w<6;++w){uint64_t pa=w<5?sheng_gmu_window_physical[w]:0x3da0000;size_t bytes=w<5?sheng_gmu_window_bytes[w]:0x40000;
  IODeviceMemory *m=IODeviceMemory::withRange(pa,bytes);gtsColdMaps83[w]=m?m->map(kIOMapAnywhere|kIOMapInhibitCache|(w==5?kIOMapReadOnly:0)):nullptr;OSSafeReleaseNULL(m);
  if(!gtsColdMaps83[w]){kprintf("GTSCOLD83 refused=mmio-map window=%u\n",w);return;}gtsColdVa83[w]=reinterpret_cast<volatile uint32_t *>(gtsColdMaps83[w]->getVirtualAddress());
 }
 if(coldFault83())return;
 uint32_t reset=gtsColdVa83[0][(REG_GMU_CM3_SYSRESET*4-SHENG_GMU_CORE_GPU_DELTA)/4],hfi=gtsColdVa83[0][(REG_GMU_HFI_CTRL_STATUS*4-SHENG_GMU_CORE_GPU_DELTA)/4],rsc=gtsColdVa83[1][REG_RSCC_SEQ_BUSY_DRV0],ret=gtsColdVa83[4][REG_CX_MISC_TCM_RET_CNTL];
 if(reset!=1 || hfi || rsc || ret){kprintf("GTSCOLD83 refused=not-cold reset=%x hfi=%x rsc=%x ret=%x\n",reset,hfi,rsc,ret);return;}
 // No unhandled CPU interrupt: poll actual status/queues with both delivery masks asserted.
 const uint32_t masks[]={REG_GMU_GMU2HOST_INTR_MASK,REG_GMU_AO_HOST_INTERRUPT_MASK};
 for(unsigned i=0;i<2;++i){uint32_t at=masks[i]*4-SHENG_GMU_CORE_GPU_DELTA,value=0;if(coldWrite83(nullptr,0,at,~0u) || coldRead83(nullptr,0,at,&value) || (value&(i?SHENG_GMU_AO_FATAL_MASK:SHENG_GMU_CM3_FATAL_MASK))!=(i?SHENG_GMU_AO_FATAL_MASK:SHENG_GMU_CM3_FATAL_MASK)){kprintf("GTSCOLD83 refused=irq-mask index=%u readback=%x\n",i,value);return;}}
 gtsColdDevice83.io={nullptr,{0},coldRead83,coldWrite83,coldBarrier83};for(unsigned i=0;i<5;++i)gtsColdDevice83.io.bytes[i]=sheng_gmu_window_bytes[i];
 gtsColdDevice83.services={nullptr,coldSha83,coldNow83,coldWait83};
 ShengGmuMemory *mem[]={&gtsColdConfig83.icache,&gtsColdConfig83.dummy,&gtsColdConfig83.debug,&gtsColdConfig83.log,&gtsColdConfig83.hfi};
 for(unsigned i=0;i<5;++i)*mem[i]={static_cast<volatile uint32_t *>(gtsColdPayloads83[i].cpu),(size_t)gtsColdPayloads83[i].bytes,gtsColdPayloads83[i].iova};
 gtsColdConfig83.chip_id=SHENG_GMU_CHIP_ID;gtsColdConfig83.firmware=firmware->firmware;gtsColdConfig83.firmware_bytes=firmware->bytes;gtsColdConfig83.poll_budget=100;
 const ShengGmuStartupLimits limits={500,100,50000,500000};
 kprintf("GTSCOLD83 begin source=Samsung-original windows=5 native4k=1 cpu-wc=1 acd=0 ifpc=0 irq-delivery=masked attempt=1\n");
 ShengGmuStatus status=ShengGmuColdStart(&gtsColdDevice83,&gtsColdConfig83,startup,&limits,&gtsColdResult83);
 const auto &l=gtsColdResult83.load;const auto &p=gtsColdResult83.protocol;
 kprintf("GTSCOLD83 status=%u phase=%u hash=%u fw-init=%x hfi=%x ready=%u/%u reset-verified=%u retained=%u poisoned=%u ao=%x cm3=%x writes=%u reads=%u\n",status,l.phase,l.complete_hash_verified,l.firmware_init_result,l.hfi_status,l.firmware_ready_observed,l.hfi_ready_observed,l.reset_verified,l.resources_must_retain,gtsColdDevice83.poisoned,l.ao_fault_status,l.cm3_fault_status,l.write_attempts,l.read_attempts);
 kprintf("GTSCOLD83 protocol=%u stage=%u commands=%u ack-mask=%x fw-error=%x transport=%u health=%u elapsed-us=%llu acceleration=0\n",gtsColdResult83.protocol_status,p.stage,p.published_commands,p.acknowledged_stages,p.firmware_error,p.transport_status,gtsColdResult83.health_status,p.elapsed_us);
 if(status==ShengGmuSuccess && gtsColdDevice83.startup.completed && !gtsColdDevice83.poisoned)gts_gmu_gx_start84(&gtsColdDevice83);
 // Always retain maps, native tables, queues, static config and original firmware. Never auto-retry.
}
