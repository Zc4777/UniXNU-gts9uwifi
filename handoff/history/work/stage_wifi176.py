from pathlib import Path
import re,shutil,json,hashlib
C=Path(__file__).resolve().parents[1];R=C/'work/wifi176';D=Path.home()/'unixnu-work/UniXNU-gts9uwifi';P=D/'package';src=(R/'refs/sheng/package/WifiProbe.cpp').read_text()
def section(a,z):return src[src.index(a):src.index(z)]
for n in ['WifiPcieTables.h','BootResetCore.h']:shutil.copyfile(R/'refs/sheng/package'/n,P/n)
ubuntu=(C/'work/fix175/refs/ubuntu/kernel/dts/sm8550-samsung-gts9uwifi.dts').read_text();a=ubuntu.index('qcom,wlan-pdc-init =');z=ubuntu.index(';',a)
messages=re.findall(r'"([^"\n]+)"',ubuntu[a:z]);assert len(messages)==13
h='''// SPDX-License-Identifier: GPL-2.0-only
// Samsung X910 board data from agcarbajo Ubuntu ab3240123ce64f9be08f5e225cd27f53835d0589.
#pragma once
#include <stdint.h>
static constexpr const char *gtsWlanPdc176[]={
'''+''.join('    '+json.dumps(s)+',\n' for s in messages)+'''};
struct GtsWlanRail176 {const char *name;uint32_t mv;};
static constexpr GtsWlanRail176 gtsWlanRails176[]={
    {"smpg5",1000},{"ldob15",1800},{"ldog3",1200},{"smpg2",980},
    {"smpe4",952},{"smpg4",1352},{"smpg6",1904}
};
''';(P/'GtsWifiPower176.h').write_text(h)
# PCIe bring-up is taken from the same SM8550 upstream implementation, with
# board power callbacks and strict boundaries for the initial hardware probe.
head='''// SPDX-License-Identifier: BSD-2-Clause-Patent
// Adapted from UniXNU-sheng WifiProbe.cpp 1108068537d5396edb2c63b2f8c6f5b97b0a4bbc.
// v176: Samsung X910 power/PCIe probe only. No endpoint DMA or firmware execution.
#include <IOKit/IOLib.h>
#include <IOKit/IODeviceMemory.h>
#include <kern/thread.h>
#include <pexpert/pexpert.h>
#include "WifiPcieTables.h"
#include "BootResetCore.h"
extern "C" int gts_wifi_power176(void);
extern "C" {volatile uint32_t native_wifi_stats[29],native_wifi_pmic[472],native_wifi_pon[12],native_wifi_ldo[24],native_wifi_ep[16];}
namespace {
'''
base=section('constexpr uint64_t kGcc','// ---- PMIC state')
pmic=section('constexpr uint64_t kSpmiCore','// The candidate regulator peripherals')
clk=section('void pmicSleepClk(','void pmicSurvey(')
prep=section('void pmicPrepare()','// The WCN7850 PMU\'s six supplies')
prep=prep.replace('    pmicSurvey(false);\n    pmicPon(p);\n    pmicFind1800(p, native_wifi_ldo);\n','')
bring=section('void bringUp(Window &gcc, Window &tlmm)','void wifiThread(')
bring=bring.replace('    const int rails = sheng_wcn_power_get(SHENG_WCN_WLAN);\n    IOSleep(20);\n    if (gPmic.obs.va) {pmicSurvey(true); pmicFind1800(gPmic, native_wifi_ldo + 12);}', '''    // Start from a deasserted radio before AOP programs its power handshake.
    setPin(t,kPerst,1u|1u<<9,0);
    setPin(t,kWlanEn,1u|7u<<6|1u<<9,0);
    IOSleep(10);
    pmicPrepare();
    if(native_wifi_pmic[10]!=0 && native_wifi_pmic[10]!=0xff){native_wifi_stats[0]=-8;return;}
    const int rails=gts_wifi_power176();
    kprintf("GTSWIFI176 power-result=%d sleep-clock=%x\\n",rails,native_wifi_pmic[10]);''')
bring=bring.replace('    if (rails) {native_wifi_stats[0] = -9; return;}','    if (rails) {native_wifi_stats[0] = -9; return;}')
# At this phase no requester-ID mapping, SMMU programming, or bus master is allowed.
a=bring.index('    // qcom_pcie_config_sid_1_9_0:');z=bring.index('    // qcom_pcie_post_init_2_7_0',a);bring=bring[:a]+bring[z:]
bring=bring.replace('d[kCommand / 4] |= 0x6u;','d[kCommand / 4] = (d[kCommand / 4] & ~4u) | 2u;')
bring=bring.replace('        if ((config.va[0] & 0xffff) == 0x17cb) endpointProbe(a, config.va, d);','''        kprintf("GTSWIFI176 endpoint=%08x ltssm=%x link=%x elapsed-ms=%u dma=0 firmware=0\\n",native_wifi_stats[15],native_wifi_stats[13],native_wifi_stats[14],native_wifi_stats[16]);
        // Configuration reads only. Require exact WCN7850 identity before a
        // later candidate may assign BARs, map DMA or enable bus mastering.
        if(native_wifi_stats[15]!=0x110717cbu)native_wifi_stats[0]=-18;''')
tail='''void wifiThread(void *,wait_result_t) {
    thread_set_thread_name(current_thread(),"gts-wifi");
    IOSleep(20000); // existing GPU/RPMh initialization and ADSP owner start first
    Window gcc={},tlmm={};
    if(!mapWindow(gcc,kGcc,0x80000) || !mapWindow(tlmm,kTlmm,0x60000)){native_wifi_stats[0]=-1;release(gcc);release(tlmm);thread_terminate(current_thread());return;}
    kprintf("GTSWIFI176 begin probe=pcie endpoint-dma=0\\n");
    bringUp(gcc,tlmm);
    if((int32_t)native_wifi_stats[0]<0) {
        setPin(tlmm.va,kPerst,1u|1u<<9,0);
        setPin(tlmm.va,kWlanEn,1u|7u<<6|1u<<9,0);
    }
    kprintf("GTSWIFI176 result stage=%d power=%x phy=%x dbg=%x/%x endpoint=%x gpio=%x\\n",(int32_t)native_wifi_stats[0],native_wifi_stats[11],native_wifi_stats[12],native_wifi_stats[13],native_wifi_stats[14],native_wifi_stats[15],pinWord(tlmm.va));
    release(tlmm);release(gcc);thread_terminate(current_thread());
}
}
extern "C" void gts_wifi_start176(void) {
    static unsigned started=0;unsigned enabled=1;
    PE_parse_boot_argn("gts-wifi",&enabled,sizeof(enabled));
    if(!enabled || !__sync_bool_compare_and_swap(&started,0u,1u))return;
    thread_t t=THREAD_NULL;int rc=kernel_thread_start(wifiThread,nullptr,&t);
    if(rc)kprintf("GTSWIFI176 thread-error=%x\\n",rc);else thread_deallocate(t);
}
'''
(P/'WifiProbe.cpp').write_text(head+base+pmic+clk+prep+bring+tail)
assert 'endpointProbe(' not in (P/'WifiProbe.cpp').read_text()
assert 'smmu' not in bring.lower() and '0x2c00' not in bring
# All QMP and rail requests run through the existing ADSP/AOP owner, so no
# second mailbox instance or concurrent RSC user is introduced.
p=P/'AdspProbe.cpp'
if not (R/'backups/package/AdspProbe.cpp').exists():shutil.copyfile(p,R/'backups/package/AdspProbe.cpp')
s=(R/'backups/package/AdspProbe.cpp').read_text().replace('#include "QcomQmp.h"','#include "QcomQmp.h"\n#include "GtsWifiPower176.h"')
s=s.replace('volatile uint32_t gPending, gRscDone;','volatile uint32_t gPending, gRscDone;\nvolatile unsigned gWlanRequest176;\nvolatile int gWlanResult176;')
at=s.index('void adspThread(void *, wait_result_t)')
owner='''// Executes on the existing ADSP thread after its proxy-vote handover.
// A timed-out transaction is retained; no finish/replay on unproven completion.
bool wlanWrite176(uint32_t address,uint32_t value) {
    if(gTcs!=1 || gLayout.tcs_stride!=672 || !gHandedOver)return false;
    const uint32_t b=kRscTcs+gLayout.tcs_stride*(unsigned)gTcs;
    if(rd(gRsc,b+gLayout.control) || rd(gRsc,b+gLayout.cmd_enable) || rd(gRsc,b+gLayout.status)!=1)return false;
    __atomic_fetch_and(&gRscDone,~gRscIrqBits,__ATOMIC_ACQ_REL);
    QcomRpmhWrite writes[16];unsigned n=qcom_rpmh_active_request(&gLayout,1,&address,&value,1,writes,16);
    if(!n)return false;
    for(unsigned i=0;i<n;++i)wr(gRsc,kRscTcs+writes[i].offset,writes[i].value);
    bool done=waitUntil(100,[]{return (__atomic_load_n(&gRscDone,__ATOMIC_ACQUIRE)&gRscIrqBits)!=0 || (rd(gRsc,kRscTcs+gLayout.irq_status)&gRscIrqBits)!=0;});
    if(!done || rd(gRsc,b+gLayout.status)!=1)return false;
    n=qcom_rpmh_finish(&gLayout,1,writes,16);
    for(unsigned i=0;i<n;++i)wr(gRsc,kRscTcs+writes[i].offset,writes[i].value);
    return !rd(gRsc,b+gLayout.control) && !rd(gRsc,b+gLayout.cmd_enable);
}
int wlanConfigure176() {
    if(!gHandedOver || gQmp.state!=QcomQmpOpen)return -1;
    auto db=static_cast<uint8_t *>(IOMallocData(kCmdDbSize));if(!db)return -2;
    QcomRpmhResource rails[7]={};bool valid=readCmdDb(db);
    for(unsigned i=0;valid && i<7;++i)valid=qcom_cmd_db_find(db,kCmdDbSize,gtsWlanRails176[i].name,&rails[i])==0 && ((rails[i].address>>16)&7)==4;
    IOFreeData(db,kCmdDbSize);
    if(!valid)return -3;
    for(const char *msg:gtsWlanPdc176) {
        if(qcom_qmp_send(&gQmp,msg)!=QcomQmpSending)return -4;
        if(!waitUntil(1000,[]{return qcom_qmp_step(&gQmp)==QcomQmpOpen;})){qcom_qmp_abandon(&gQmp);return -5;}
    }
    for(unsigned i=0;i<7;++i) {
        // Preserve a larger retained voltage request instead of lowering it.
        uint32_t mv=gtsWlanRails176[i].mv;
        for(unsigned t=0;t<7;++t)for(unsigned c=0;c<16;++c) {
            uint32_t b=kRscTcs+gLayout.tcs_stride*t+gLayout.cmd_stride*c;
            if((rd(gRsc,b+gLayout.cmd_msgid)&0x10000) && rd(gRsc,b+gLayout.cmd_addr)==rails[i].address) {
                uint32_t prior=rd(gRsc,b+gLayout.cmd_data);if(prior>mv && prior<2500)mv=prior;
            }
        }
        if(!wlanWrite176(rails[i].address+8,7) || !wlanWrite176(rails[i].address,mv) || !wlanWrite176(rails[i].address+4,1))return -6;
        kprintf("GTSWIFI176 rail=%s addr=%x mv=%u enabled=1\\n",gtsWlanRails176[i].name,rails[i].address,mv);
    }
    return 0;
}

'''
s=s[:at]+owner+s[at:]
s=s.replace('    for (;;) {\n        bool pending = false;','''    for (;;) {
        if(__atomic_load_n(&gWlanRequest176,__ATOMIC_ACQUIRE)==1 && gHandedOver) {
            gWlanResult176=wlanConfigure176();
            __atomic_store_n(&gWlanRequest176,2u,__ATOMIC_RELEASE);
        }
        bool pending = false;''')
s+='''
extern "C" int gts_wifi_power176(void) {
    unsigned zero=0;
    if(!__atomic_compare_exchange_n(&gWlanRequest176,&zero,1u,false,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE))return -10;
    wake(kEvSend);
    for(unsigned i=0;i<2250;++i){if(__atomic_load_n(&gWlanRequest176,__ATOMIC_ACQUIRE)==2)return gWlanResult176;IOSleep(20);wake(kEvSend);}
    return -11;
}
'''
p.write_text(s)
p=P/'GtsLegacyDisplay.cpp';s=(R/'backups/package/GtsLegacyDisplay.cpp').read_text().replace('extern "C" void gts_battery_start167(void);','extern "C" void gts_battery_start167(void);\nextern "C" void gts_wifi_start176(void);').replace('gts_audio_start170();','gts_audio_start170();gts_wifi_start176();');p.write_text(s)
p=D/'scripts/build-gts-legacy-display.py';s=(R/'backups/scripts/build-gts-legacy-display.py').read_text().replace("['GtsBacklight170','GtsAudioStart170','AdspProbe','AudioProbe','ShengAudioService']","['GtsBacklight170','GtsAudioStart170','AdspProbe','AudioProbe','ShengAudioService','WifiProbe']")
s=s.replace("    if unit=='AudioProbe':", "    if unit=='WifiProbe':command+=['-Wno-unused-function','-Wno-unused-const-variable']\n    if unit=='AudioProbe':")
s=s.replace("peripheral_sources=[ROOT/'kits/gts9uwifi/GtsDsi170.h',ROOT/'kits/gts9uwifi/GtsCs35l45.h']", "peripheral_sources=[ROOT/'kits/gts9uwifi/GtsDsi170.h',ROOT/'kits/gts9uwifi/GtsCs35l45.h',ROOT/'kits/gts9uwifi/GtsWifiPower176.h',ROOT/'kits/gts9uwifi/WifiPcieTables.h',ROOT/'kits/gts9uwifi/BootResetCore.h']")
p.write_text(s)
for n in ['WifiProbe.cpp','WifiPcieTables.h','BootResetCore.h','GtsWifiPower176.h','AdspProbe.cpp','GtsLegacyDisplay.cpp']:shutil.copyfile(P/n,R/'sources'/n)
print('STAGED176 Samsung PDC and rail job serialized on existing ADSP owner; PCIe identity probe, endpoint DMA disabled',flush=True)
