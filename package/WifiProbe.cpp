// SPDX-License-Identifier: BSD-2-Clause-Patent
// Adapted from UniXNU-sheng WifiProbe.cpp 1108068537d5396edb2c63b2f8c6f5b97b0a4bbc.
// v177: Samsung power/PCIe, memory-only BHI and read-only DMA inventory.
// Endpoint DMA and firmware execution remain disabled pending this observation.
#include <IOKit/IOLib.h>
#include <IOKit/IODeviceMemory.h>
#include <kern/thread.h>
#include <pexpert/pexpert.h>
#include "WifiPcieTables.h"
#include "BootResetCore.h"
#include "GtsWifiPreflight177.h"
extern "C" int gts_wifi_power176(void);
extern "C" bool gts_audio_bootstrap_finished186(void);
extern "C" void gts_wifi_run178(volatile uint32_t *,volatile uint32_t *,volatile uint32_t *,volatile uint32_t *,size_t);
extern "C" {volatile uint32_t native_wifi_stats[29],native_wifi_pmic[472],native_wifi_pon[12],native_wifi_ldo[24],native_wifi_ep[16];}
namespace {
constexpr uint64_t kGcc = 0x100000, kTlmm = 0xf100000, kParf = 0x1c00000, kDbi = 0x60000000, kPhy = 0x1c06000, kTcsrClkref = 0x1fd5000;
constexpr uint64_t kAtu = 0x60001000, kConfig = 0x60100000;
constexpr uint32_t kVote8 = 0x52008, kVote0 = 0x52000, kGdsc = 0x6b004, kPhyGdsc = 0x6c000, kCollapse = 0x52020;
// slv_axi, mstr_axi, cfg_ahb, aux, pipe, slv_q2a, cnoc_sf, aggre_noc, ddrss_sf, phy_rchng
constexpr uint32_t kBranches[] = {0x6b020, 0x6b02c, 0x6b038, 0x6b03c, 0x6b048, 0x6b01c, 0x10030, 0x1003c, 0x1004c, 0x6b054};
constexpr uint32_t kNeeded = 0xf;   // slv_axi, mstr_axi, cfg_ahb, aux
constexpr unsigned kGpios[] = {80, 82, 94};
constexpr uint32_t kParfLtssm = 0x1b0, kParfPhyCtrl = 0x40, kLinkControl = 0x80;
constexpr unsigned kWlanEn = 80, kPerst = 94, kClkReq = 95;
// gcc-sm8550.c: block resets, the pipe source mux (0 PHY, 2 TCXO) and the aux (TCXO) and rchng (GPLL0 even / 3) sources
constexpr uint32_t kPcieBcr = 0x6b000, kPhyBcr = 0x6c01c, kPipeMux = 0x6b070, kAuxRcg = 0x6b074, kRchngRcg = 0x6b058;
constexpr uint32_t kVote8Bits = 0x7f, kVote0Bits = 1u << 12 | 1u << 19 | 1u << 22;
// pcie-qcom.c
constexpr uint32_t kParfSysCtrl = 0x0, kParfPmCtrl = 0x20, kParfDbiBase = 0x350, kParfDbiBaseHi = 0x354, kParfMhiClockReset = 0x174;
constexpr uint32_t kParfAxiHalt = 0x1a8, kParfAtuBase = 0x634, kParfAtuBaseHi = 0x638, kParfDeviceType = 0x1000;
constexpr uint32_t kParfSlvSpace = 0x358, kParfSlvSpaceHi = 0x35c, kSlvSpaceBytes = 0x80000000;
// pcie-designware.h
constexpr uint32_t kPortDebug0 = 0x728, kPortDebug1 = 0x72c, kBusNumbers = 0x18, kCommand = 0x4;

struct Window {IOMemoryMap *map; volatile uint32_t *va;};
bool mapWindow(Window &w, uint64_t base, uint64_t size, IOOptionBits cache = kIOMapInhibitCache) {
    IODeviceMemory *memory = IODeviceMemory::withRange(base, size);
    w.map = memory ? memory->map(kIOMapAnywhere | cache) : nullptr;
    if (memory) memory->release();
    w.va = w.map ? reinterpret_cast<volatile uint32_t *>(w.map->getVirtualAddress()) : nullptr;
    return w.va != nullptr;
}
void release(Window &w) {if (w.map) w.map->release(); w = {};}

// TLMM pin config: pull in bits 0-1 (1 down, 3 up), function in 2-5, drive (mA / 2 - 1) in 6-8, output enable bit 9; io bit 1 drives
void setPin(volatile uint32_t *tlmm, unsigned pin, uint32_t config, int level) {
    if (level >= 0) tlmm[(pin * 0x1000 + 4) / 4] = level ? 2u : 0u;
    tlmm[pin * 0x1000 / 4] = config;
    if (level >= 0) tlmm[(pin * 0x1000 + 4) / 4] = level ? 2u : 0u;
}

uint32_t pinWord(volatile uint32_t *tlmm) {
    uint32_t gpios = 0;
    for (unsigned i = 0; i < 3; ++i) gpios |= (tlmm[(kGpios[i] * 0x1000 + 4) / 4] & 3u) << (8 * i);
    return gpios;
}

bool waitClear(volatile uint32_t *reg, uint32_t mask, unsigned tries, unsigned *used = nullptr) {
    unsigned i = 0;
    for (; i < tries && (*reg & mask); ++i) IODelay(100);
    if (used) *used = i;
    return !(*reg & mask);
}

void pulseReset(volatile uint32_t *gcc, uint32_t bcr) {
    gcc[bcr / 4] |= 1u;
    IODelay(1000);
    gcc[bcr / 4] &= ~1u;
    IODelay(1000);
}

constexpr uint64_t kSpmiCore = 0xc400000, kSpmiObs = 0xc440000, kSpmiChn = 0xc500000, kSpmiCnfg = 0xc42d000;
constexpr uint32_t kSleepClkPpid = 0x0ba, kMaxRegs = 112;
// The PMIC regulator peripherals the six rails live in, by the low byte of the PPID: SMPS n at 0x9b00 + 0x300 * (n - 1) pages (smps1 0x9b ... smps6 0xaa, the
// pattern seen in the first scan: smps4 0xa4, smps6 0xaa), LDO15 at 0x4e. Every SID 0 to 15 is looked at for these.
constexpr uint8_t kRegPages[] = {0x9b, 0x9e, 0xa1, 0xa4, 0xa7, 0xaa, 0x4e};

struct Pmic {Window core, cnfg, obs, chn; br_arbiter arb; uint32_t apids;};
Pmic gPmic;

bool pmicOpen(Pmic &p) {
    if (p.core.va && p.cnfg.va && p.obs.va && p.chn.va) return true;
    release(p.core); release(p.cnfg); release(p.obs); release(p.chn);
    p.arb.ee = 0;
    if (!mapWindow(p.core, kSpmiCore, 0x3000) || !mapWindow(p.cnfg, kSpmiCnfg, 0x4000)) return false;
    p.arb.core = p.core.va; p.arb.cnfg = p.cnfg.va;
    native_wifi_pmic[0] = p.core.va[0];
    p.apids = p.core.va[BR_FEATURES / 4] & BR_FEATURES_APIDS_MASK;
    native_wifi_pmic[1] = p.apids;
    if (p.core.va[0] < BR_VERSION_V7_MIN || p.core.va[0] >= BR_VERSION_V8_MIN || !p.apids || p.apids > 1024) return false;
    return mapWindow(p.obs, kSpmiObs, ((uint64_t)BR_OBS_APID_STRIDE * p.apids + 0xfff) & ~0xfffull) &&
           mapWindow(p.chn, kSpmiChn, (uint64_t)BR_CHNL_APID_STRIDE * p.apids);
}

int pmicApid(Pmic &p, uint32_t ppid, int *owner) {
    int found = -1;
    for (uint32_t i = 0; i < p.apids; ++i) {
        const uint32_t map = p.core.va[(BR_APID_MAP + 4 * i) / 4];
        if (!map || ((map >> 8) & 0xfff) != ppid) continue;
        const int o = (int)(p.cnfg.va[(BR_CNFG_OWNER + 4 * i) / 4] & 7u);
        if (found < 0 || o == p.arb.ee) {found = (int)i; *owner = o;}
    }
    return found;
}

void pmicSleepClk(Pmic &p, int apid, volatile uint32_t *out) {
    static const uint8_t regs[] = {0x04, 0x05, 0x40, 0x41, 0x42, 0x43, 0x44, 0x45, 0x46, 0x4a};
    uint32_t w[3] = {0, 0, 0};
    for (unsigned i = 0; i < sizeof regs; ++i) {
        uint8_t v = 0xee;
        br_read8(p.obs.va, &p.arb, apid, regs[i], &v);
        w[i / 4] |= (uint32_t)v << (8 * (i % 4));
    }
    out[0] = w[0]; out[1] = w[1]; out[2] = w[2];
}

void pmicPrepare() {
    Pmic &p = gPmic;
    if (!pmicOpen(p)) {native_wifi_pmic[10] = 1; return;}
    int owner = -1;
    const int apid = pmicApid(p, kSleepClkPpid, &owner);
    native_wifi_pmic[3] = apid < 0 ? 0xffff : (uint32_t)apid | (uint32_t)owner << 16;
    if (apid < 0) {native_wifi_pmic[10] = 2; return;}
    pmicSleepClk(p, apid, native_wifi_pmic + 4);
    const uint32_t mode = native_wifi_pmic[4] >> 16 & 0xff, source = native_wifi_pmic[5] >> 16 & 0xff, enable = native_wifi_pmic[6] & 0xff;
    if ((enable & 0x80) && (mode & 3) == 1 && (source & 0xf) == 2) {native_wifi_pmic[10] = 0xff;}
    else if (owner != 0) native_wifi_pmic[10] = 3;
    else if ((native_wifi_pmic[4] >> 8 & 0xff) < 0x10 || (native_wifi_pmic[4] >> 8 & 0xff) > 0x13) native_wifi_pmic[10] = 4;   // not a LV/MV pin: other register layout
    else {
        // pull disabled, power source 0, source function, output mode, master enable (the order the pinctrl driver applies them)
        int rc = br_write8(p.chn.va, apid, 0x42, 5);
        if (!rc) rc = br_write8(p.chn.va, apid, 0x41, 0);
        if (!rc) rc = br_write8(p.chn.va, apid, 0x44, 2);
        if (!rc) rc = br_write8(p.chn.va, apid, 0x40, 1);
        if (!rc) rc = br_write8(p.chn.va, apid, 0x46, 0x80);
        native_wifi_pmic[10] = rc ? 0x10u + (uint32_t)rc : 0;
    }
    pmicSleepClk(p, apid, native_wifi_pmic + 7);
    if((native_wifi_pmic[7]>>16&3)!=1 || (native_wifi_pmic[8]>>16&15)!=2 || !(native_wifi_pmic[9]&0x80))native_wifi_pmic[10]=0x20;
}


// Inspect the currently running apps SMMU after UFS/USB have acquired their
// contexts. This stage performs NO SMMU writes and never starts endpoint DMA.
void inspectDma177() {
 Window w={};if(!mapWindow(w,0x15000000,0x100000)){kprintf("GTSWIFI177 smmu-map=failed\n");return;}
 auto r=[&](size_t o){return w.va[o/4];};
 uint32_t cr0=r(0),id0=r(0x20),id1=r(0x24),id2=r(0x28),gf=r(0x48);
 unsigned slots=id0&255,banks=id1&255;size_t page=(id1>>31)?65536:4096,pages=size_t(1)<<(((id1>>28)&7)+1);
 kprintf("GTSWIFI177 smmu-readonly=1 cr0=%x id=%x/%x/%x gfsr=%x slots=%u banks=%u\n",cr0,id0,id1,id2,gf,slots,banks);
 if((id0&(1u<<8)) || banks>128 || !banks || (pages+banks)*page>0x100000){release(w);return;}
 bool used[128]={};unsigned available=0,first=slots,matched=0;
 for(unsigned i=0;i<slots;++i){uint32_t smr=r(0x800+4*i),s2=r(0xc00+4*i);
  if((smr&0x80000000u) && !(s2&0x30000) && (s2&255)<banks)used[s2&255]=true;
  if(gtsWifiSid177(smr,0x1401)){++matched;kprintf("GTSWIFI177 sid1401-match slot=%u smr=%x s2cr=%x\n",i,smr,s2);}
  if(!smr && (s2&0x30000)==0x20000){++available;if(first==slots)first=i;}
 }
 unsigned free=0,firstBank=banks;
 for(unsigned i=(id1>>16)&255;i<banks;++i){size_t b=(pages+i)*page;
  // Two aligned 32-bit reads suffice for a diagnostic of quiescent roots.
  if(!used[i] && !(r(b)&1) && !r(b+0x20) && !r(b+0x24) && !r(b+0x28) && !r(b+0x2c)){
   if(free++==0){firstBank=i;kprintf("GTSWIFI177 free-bank=%u cbar=%x cba2r=%x sctlr=%x fsr=%x\n",i,r(page+4*i),r(page+0x800+4*i),r(b),r(b+0x58));}
  }
 }
 kprintf("GTSWIFI177 dma-inventory matches=%u free-slots=%u first-slot=%u free-banks=%u first-bank=%u enabled=0\n",matched,available,first,free,firstBank);
 release(w);
}

// Memory decode only: inspect BHI/MHI before introducing a DMA domain and
// firmware worker. Root and endpoint BME stay clear throughout this stage.
void inspectEndpoint177(volatile uint32_t *a,volatile uint32_t *c,volatile uint32_t *d,volatile uint32_t *parf, bool startRuntime) {
 kprintf("GTSWIFI183 phase=inspect-endpoint\n");
 inspectDma177();
 if(c[0]!=0x110717cbu || (c[1]&4) || (d[1]&4)){kprintf("GTSWIFI177 refused=identity-or-bme\n");return;}
 c[1]=(c[1]&0xffffu)&~6u;
 kprintf("GTSWIFI183 phase=bar-sizing\n");
 uint32_t saved=c[4];c[4]=0xffffffffu;__asm__ volatile("dsb sy":::"memory");uint32_t mask=c[4];c[4]=saved;
 GtsWifiBar177 bar={};if(!gtsWifiBar177(mask,&bar)){kprintf("GTSWIFI177 refused=bar-mask mask=%x\n",mask);return;}
 volatile uint32_t *r=a+0x200/4;
 r[2]=bar.address;r[3]=0;r[4]=bar.address+bar.size-1;r[8]=0;r[5]=bar.address;r[6]=0;r[0]=0;r[1]=1u<<31;
 __asm__ volatile("dsb sy":::"memory");
 if(!(r[1]&(1u<<31))){kprintf("GTSWIFI177 refused=atu\n");return;}
 d[0x20/4]=((bar.address+bar.size-1)&0xfff00000u)|((bar.address>>16)&0xfff0);
 c[4]=bar.address|bar.flags;if((bar.flags&6)==4)c[5]=0;
 c[1]=((c[1]&0xffffu)&~4u)|2u;__asm__ volatile("dsb sy":::"memory");
 if(c[4]!=(bar.address|bar.flags) || (c[1]&6)!=2){kprintf("GTSWIFI177 refused=bar-readback\n");return;}
 Window w={};if(!mapWindow(w,bar.address,bar.size)){kprintf("GTSWIFI177 refused=bar-map\n");return;}
 kprintf("GTSWIFI183 phase=mhi-registers\n");
 auto m=w.va;uint32_t bhi=m[0x28/4],bhie=m[0x2c/4];
 kprintf("GTSWIFI177 bar=%x size=%x subsystem=%x command=%x/%x mhiver=%x mhicfg=%x bhioff=%x bhieoff=%x ctrl=%x status=%x dma=0 firmware=0\n",bar.address,bar.size,c[0x2c/4],c[1]&0xffff,d[1]&0xffff,m[2],m[4],bhi,bhie,m[0x38/4],m[0x48/4]);
 if(bhi>=0x100 && !(bhi&3) && bhi<=bar.size-0x40)kprintf("GTSWIFI177 bhi-version=%x/%x execution-env=%x image-status=%x\n",m[bhi/4],m[(bhi+4)/4],m[(bhi+0x28)/4],m[(bhi+0x2c)/4]);
 native_wifi_stats[0]=18;
 if (startRuntime) {
  kprintf("GTSWIFI184 phase=runtime-handoff\n");
  gts_wifi_run178(c,d,parf,m,bar.size); // retains every MMIO mapping and DMA lease for this boot
 } else {
  kprintf("GTSWIFI183 pcie-only-done endpoint=110717cb dma=0 firmware=0\n");
 }
 release(w);
}

void bringUp(Window &gcc, Window &tlmm, bool startRuntime) {
    volatile uint32_t *g = gcc.va, *t = tlmm.va;
    // Start from a deasserted radio before AOP programs its power handshake.
    setPin(t,kPerst,1u|1u<<9,0);
    setPin(t,kWlanEn,1u|7u<<6|1u<<9,0);
    IOSleep(10);
    pmicPrepare();
    if(native_wifi_pmic[10]!=0 && native_wifi_pmic[10]!=0xff){native_wifi_stats[0]=-8;return;}
    const int rails=gts_wifi_power176();
    kprintf("GTSWIFI176 power-result=%d sleep-clock=%x\n",rails,native_wifi_pmic[10]);
    if (rails) {native_wifi_stats[0] = -9; return;}
    IOSleep(5);
    kprintf("GTSWIFI180 phase=wlan-reset\n");
    // PERST# held low, CLKREQ# to its PCIe function, then WLAN_EN high and the WCN7850 power-up delay (pwrseq-qcom-wcn.c: 50 ms)
    setPin(t, kPerst, 1u | 1u << 9, 0);
    setPin(t, kClkReq, 3u | 1u << 2, -1);
    // the chip may still run what an earlier start left: WLAN_EN goes low first so that it starts from nothing
    setPin(t, kWlanEn, 3u | 7u << 6 | 1u << 9, 0);
    IOSleep(150);
    setPin(t, kWlanEn, 3u | 7u << 6 | 1u << 9, 1);
    IOSleep(60);
    native_wifi_stats[10] = pinWord(t);
    // what the pin registers hold now (a write TZ or the hypervisor drops reads back as written-nothing)
    native_wifi_stats[17] = (t[kWlanEn * 0x1000 / 4] & 0xffff) | t[(kWlanEn * 0x1000 + 4) / 4] << 16;
    native_wifi_stats[18] = (t[kPerst * 0x1000 / 4] & 0xffff) | t[(kPerst * 0x1000 + 4) / 4] << 16;
    native_wifi_stats[19] = (t[kClkReq * 0x1000 / 4] & 0xffff) | t[(kClkReq * 0x1000 + 4) / 4] << 16;
    native_wifi_stats[0] = 10;

    // both GDSCs are votable: a set bit in the collapse register (PCIe0 bit 0, PHY bit 3) keeps them collapsed
    kprintf("GTSWIFI180 phase=gdscr-vote\n");
    g[kCollapse / 4] &= ~(1u << 0 | 1u << 3);
    unsigned tries = 0;
    while (tries++ < 100 && (!(g[kGdsc / 4] & (1u << 31)) || !(g[kPhyGdsc / 4] & (1u << 31)))) IODelay(10);
    uint32_t power = (g[kGdsc / 4] >> 31) | (g[kPhyGdsc / 4] >> 31) << 1;
    native_wifi_stats[11] = power;
    kprintf("GTSWIFI180 power-domains=%x\n", power);
    if (power != 3) {native_wifi_stats[0] = -11; return;}
    native_wifi_stats[0] = 11;

    // sources first (an RCG takes a new CFG on CMD bit 0), the pipe mux parked on TCXO until the PHY runs, then the branch votes
    kprintf("GTSWIFI180 phase=clock-sources\n");
    g[(kAuxRcg + 4) / 4] = 0;
    g[kAuxRcg / 4] |= 1u;
    g[(kRchngRcg + 4) / 4] = 6u << 8 | 5u;
    g[kRchngRcg / 4] |= 1u;
    if(!waitClear(&g[kAuxRcg / 4],1u,100) || !waitClear(&g[kRchngRcg / 4],1u,100)){native_wifi_stats[0]=-12;return;}
    g[kPipeMux / 4] = (g[kPipeMux / 4] & ~3u) | 2u;
    g[kVote8 / 4] |= kVote8Bits;
    g[kVote0 / 4] |= kVote0Bits;
    kprintf("GTSWIFI180 phase=clock-reference\n");
    Window clkref = {};
    if (!mapWindow(clkref, kTcsrClkref, 0x1000)) {native_wifi_stats[0] = -12; return;}
    clkref.va[0x100 / 4] |= 1u;
    release(clkref);
    IODelay(200);
    uint32_t off = 0;
    for (unsigned i = 0; i < sizeof kBranches / sizeof kBranches[0]; ++i)
        if (g[kBranches[i] / 4] & (1u << 31)) off |= 1u << i;
    native_wifi_stats[11] = power | off << 8;
    kprintf("GTSWIFI180 clocks-off-mask=%x\n", off);
    if (off & ~(1u << 4)) {native_wifi_stats[0] = -12; return;}   // the pipe branch runs only once the PHY drives it
    pulseReset(g, kPcieBcr);
    pulseReset(g, kPhyBcr);
    native_wifi_stats[0] = 12;

    // qcom_pcie_init_2_7_0 after its resets, before the PHY powers on (qcom_pcie_host_init): PHY_CTRL's test power-down bit holds the PHY
    kprintf("GTSWIFI180 phase=parf-config\n");
    Window parf = {}, dbi = {};
    if (!mapWindow(parf, kParf, 0x3000) || !mapWindow(dbi, kDbi, 0x1000)) {release(parf); native_wifi_stats[0] = -13; return;}
    volatile uint32_t *f = parf.va, *d = dbi.va;
    f[kParfDeviceType / 4] = 4u;
    f[kParfPhyCtrl / 4] &= ~1u;
    f[kParfDbiBase / 4] = uint32_t(kDbi);
    f[kParfDbiBaseHi / 4] = uint32_t(kDbi >> 32);
    f[kParfAtuBase / 4] = uint32_t(kAtu);
    f[kParfAtuBaseHi / 4] = uint32_t(kAtu >> 32);
    f[kParfSlvSpace / 4] = 0;                 // qcom_pcie_configure_dbi_atu_base: the slave window spans 2 GiB << 32
    f[kParfSlvSpaceHi / 4] = kSlvSpaceBytes;
    f[kParfSysCtrl / 4] &= ~(1u << 29);
    f[kParfMhiClockReset / 4] |= 1u << 4;
    f[kParfPmCtrl / 4] &= ~(1u << 5);
    f[kParfAxiHalt / 4] |= 1u << 31;
    native_wifi_stats[0] = 13;

    // qmp_pcie_power_on: power-down control, the tables (both lanes), pipe clock from the PHY, out of reset, start, PHYSTATUS low
    kprintf("GTSWIFI180 phase=phy-start\n");
    Window phy = {};
    if (!mapWindow(phy, kPhy, 0x2000)) {release(dbi); release(parf); native_wifi_stats[0] = -14; return;}
    volatile uint32_t *p = phy.va;
    using namespace wifi_phy;
    p[kPowerDownControl / 4] |= 3u;
    for (const Init &e : kSerdes) p[e.offset / 4] = e.value;
    for (const Init &e : kTx) {p[e.offset / 4] = e.value; p[(e.offset + kTx2) / 4] = e.value;}
    for (const Init &e : kRx) {p[e.offset / 4] = e.value; p[(e.offset + kRx2) / 4] = e.value;}
    for (const Init &e : kPcs) p[e.offset / 4] = e.value;
    for (const Init &e : kPcsMisc) p[e.offset / 4] = e.value;
    g[kPipeMux / 4] &= ~3u;
    p[kSwReset / 4] &= ~1u;
    p[kStartControl / 4] |= 3u;
    IODelay(1000);
    unsigned polls = 0;
    const bool ready = waitClear(&p[kPcsStatus1 / 4], 1u << 6, 100, &polls);
    native_wifi_stats[12] = (p[kPcsStatus1 / 4] & 0xffffu) | polls << 16;
    native_wifi_pmic[17] = g[kBranches[4] / 4];
    release(phy);
    if (!ready) {release(dbi); release(parf); native_wifi_stats[0] = -14; return;}

    // Do not touch DBI while the PHY pipe branch still reports CLK_OFF.
    const bool pipeReady = waitClear(&g[kBranches[4] / 4], 1u << 31, 100);
    kprintf("GTSWIFI180 phy-ready=%u pipe-ready=%u\n", ready, pipeReady);
    if (!pipeReady) { release(dbi); release(parf); native_wifi_stats[0] = -15; return; }

    kprintf("GTSWIFI180 phase=dbi-config\n");
    // qcom_pcie_post_init_2_7_0 and the root port's bus numbers and command (dw_pcie_setup_rc)
    // Qualify the root port's PCIe capability before changing link policy.
    constexpr unsigned pcieCap = 0x70;
    if ((d[pcieCap / 4] & 0xffu) != 0x10u) {
        kprintf("GTSWIFI181 refused=root-pcie-cap id=%x\n", d[pcieCap / 4]);
        release(dbi); release(parf); native_wifi_stats[0] = -20; return;
    }
    auto control16 = [&](unsigned offset, unsigned clear, unsigned set) {
        auto reg = reinterpret_cast<volatile uint16_t *>(d) + offset / 2;
        *reg = (*reg & ~clear) | set;
    };
    control16(pcieCap + 0x10, 3u, 0);       // ASPM off during enumeration.
    control16(pcieCap + 0x28, 0x1fu, 0);    // Enable default completion timeout.
    control16(pcieCap + 0x30, 0xfu, 1u);     // Target Gen1 before LTSSM starts.
    const unsigned targetSpeed = d[(pcieCap + 0x30) / 4] & 0xfu;
    kprintf("GTSWIFI181 root-link target-gen=%u devctl2=%x linkcap=%x\n",
            targetSpeed, d[(pcieCap + 0x28) / 4] & 0xffffu, d[(pcieCap + 0x0c) / 4]);
    if (targetSpeed != 1) {
        release(dbi); release(parf); native_wifi_stats[0] = -21; return;
    }
    d[kBusNumbers / 4] = 0x00010100;   // primary 0, secondary 1, subordinate 1
    d[kCommand / 4] = (d[kCommand / 4] & ~4u) | 2u;           // memory space and bus master
    native_wifi_stats[7] = d[0];
    native_wifi_stats[0] = 14;

    // qcom_ep_reset_deassert: PERST# low for at least 100 ms, then high, then the LTSSM (qcom_pcie_2_3_2_ltssm_enable)
    IOSleep(100);
    setPin(t, kPerst, 1u | 1u << 9, 1);
    IODelay(1000);
    native_wifi_stats[0] = 15;
    kprintf("GTSWIFI180 phase=link-train\n");
    f[kParfLtssm / 4] |= 1u << 8;
    const uint64_t start = mach_absolute_time();
    unsigned ms = 0;
    for (; ms < 1000; ++ms) {
        if ((d[kPortDebug1 / 4] & (1u << 4)) && (d[kPortDebug0 / 4] & 0x3f) == 0x11) break;
        if (ms == 20) {native_wifi_pmic[19] = d[kPortDebug0 / 4]; native_wifi_pmic[21] = d[kPortDebug1 / 4];}
        IOSleep(1);
    }
    uint64_t ns = 0;
    absolutetime_to_nanoseconds(mach_absolute_time() - start, &ns);
    native_wifi_stats[16] = uint32_t(ns / 1000000);
    native_wifi_pmic[18] = (t[kPerst * 0x1000 / 4] & 0xffff) | t[(kPerst * 0x1000 + 4) / 4] << 16;
    native_wifi_pmic[20] = g[kPipeMux / 4];
    native_wifi_stats[13] = d[kPortDebug0 / 4];
    native_wifi_stats[14] = d[kPortDebug1 / 4];
    native_wifi_stats[6] = f[kParfLtssm / 4];
    native_wifi_stats[8] = d[kLinkControl / 4];
    native_wifi_stats[9] = f[kParfPhyCtrl / 4];
    if (ms == 1000) {release(dbi); release(parf); native_wifi_stats[0] = -16; return;}
    native_wifi_stats[0] = 16;

    // Observe the link over time before the first downstream config TLP.
    for (unsigned sample = 0; sample < 10; ++sample) {
        IOSleep(10);
        if (!(d[kPortDebug1 / 4] & (1u << 4)) ||
            (d[kPortDebug0 / 4] & 0x3f) != 0x11) {
            kprintf("GTSWIFI181 refused=unstable-link sample=%u\n", sample);
            release(dbi); release(parf); native_wifi_stats[0] = -22; return;
        }
    }
    // outbound iATU region 0 (unrolled at the ATU base) turns the 1 MiB config window into type 0 accesses to bus 1 device 0
    Window atu = {}, config = {};
    if (mapWindow(atu, kAtu, 0x1000) && mapWindow(config, kConfig, 0x1000)) {
        volatile uint32_t *a = atu.va;
        a[0x08 / 4] = uint32_t(kConfig);
        a[0x0c / 4] = uint32_t(kConfig >> 32);
        a[0x10 / 4] = uint32_t(kConfig + 0xfffff);
        a[0x20 / 4] = uint32_t((kConfig + 0xfffff) >> 32);
        a[0x14 / 4] = 1u << 24;
        a[0x18 / 4] = 0;
        a[0x00 / 4] = 0x4;
        a[0x04 / 4] = 1u << 31;
        unsigned i = 0;
        for (; i < 5 && !(a[0x04 / 4] & (1u << 31)); ++i) IODelay(10);
        const bool atuReady = (a[0x04 / 4] & (1u << 31)) != 0;
        const bool linkReady = (d[kPortDebug1 / 4] & (1u << 4)) &&
                               (d[kPortDebug0 / 4] & 0x3f) == 0x11;
        kprintf("GTSWIFI180 phase=endpoint-config atu-ready=%u link-ready=%u\n", atuReady, linkReady);
        if (!atuReady || !linkReady) {
            native_wifi_stats[0] = -19;
            release(config); release(atu); release(dbi); release(parf);
            return;
        }
        kprintf("GTSWIFI181 endpoint-read begin link-control=%x\n", d[kLinkControl / 4]);
        __asm__ volatile("dsb sy" ::: "memory");
        native_wifi_stats[15] = config.va[0];
        native_wifi_stats[0] = 17;
        kprintf("GTSWIFI176 endpoint=%08x ltssm=%x link=%x elapsed-ms=%u dma=0 firmware=0\n",native_wifi_stats[15],native_wifi_stats[13],native_wifi_stats[14],native_wifi_stats[16]);
        // Configuration reads only. Require exact WCN7850 identity before a
        // later candidate may assign BARs, map DMA or enable bus mastering.
        if(native_wifi_stats[15]!=0x110717cbu)native_wifi_stats[0]=-18;
        else inspectEndpoint177(a,config.va,d,f,startRuntime);
    } else native_wifi_stats[0] = -17;
    release(config); release(atu); release(dbi); release(parf);
}

enum WifiMode : unsigned { WifiFull = 1, WifiPcieOnly = 3 };

void wifiThread(void *context, wait_result_t) {
    const auto mode = static_cast<WifiMode>(reinterpret_cast<uintptr_t>(context));
    thread_set_thread_name(current_thread(),"gts-wifi");
    kprintf("GTSWIFI186 waiting=board-bootstrap mode=%u\n", mode);
    for (unsigned poll = 0; poll < 600 && !gts_audio_bootstrap_finished186(); ++poll) {
        IOSleep(100);
    }
    if (!gts_audio_bootstrap_finished186()) {
        kprintf("GTSWIFI186 stopped=board-bootstrap-timeout\n");
        thread_terminate(current_thread());
        return;
    }
    kprintf("GTSWIFI186 board-ready mode=%u\n", mode);
    Window gcc={},tlmm={};
    if(!mapWindow(gcc,kGcc,0x80000) || !mapWindow(tlmm,kTlmm,0x60000)){native_wifi_stats[0]=-1;release(gcc);release(tlmm);thread_terminate(current_thread());return;}
    kprintf("GTSWIFI176 begin probe=pcie endpoint-dma=0\n");
    bringUp(gcc,tlmm,mode == WifiFull);
    if((int32_t)native_wifi_stats[0]<0) {
        setPin(tlmm.va,kPerst,1u|1u<<9,0);
        setPin(tlmm.va,kWlanEn,1u|7u<<6|1u<<9,0);
    }
    kprintf("GTSWIFI176 result stage=%d power=%x phy=%x dbg=%x/%x endpoint=%x gpio=%x\n",(int32_t)native_wifi_stats[0],native_wifi_stats[11],native_wifi_stats[12],native_wifi_stats[13],native_wifi_stats[14],native_wifi_stats[15],pinWord(tlmm.va));
    release(tlmm);release(gcc);thread_terminate(current_thread());
}
}
extern "C" void gts_wifi_start176(void) {
    static unsigned started=0;unsigned enabled=0;
    PE_parse_boot_argn("gts-wifi",&enabled,sizeof(enabled));
    if ((enabled != WifiFull && enabled != WifiPcieOnly) ||
        !__sync_bool_compare_and_swap(&started, 0u, 1u)) return;
    thread_t t = THREAD_NULL;
    int rc = kernel_thread_start(wifiThread, reinterpret_cast<void *>(uintptr_t(enabled)), &t);
    if(rc)kprintf("GTSWIFI176 thread-error=%x\n",rc);else thread_deallocate(t);
}
