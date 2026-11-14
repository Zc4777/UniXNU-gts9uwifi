// SPDX-License-Identifier: BSD-2-Clause-Patent
// SM8550 gcc-sm8550: UniPro RCG 0x77098, GPLL0_MAIN/2 = 300MHz.
// ufs-qcom: v4+ D002 cycles bits27:16, div enable bit8, 9007 cycles bits6:0.
// Called only with both TX lanes in Hibern8, idle requests and locked GPLL0.
struct UfsUniproClockTrace {
  uint32_t cfgBefore=0, cfgAfter=0, coreBefore=0, coreAfter=0;
  uint32_t nsBefore=0, nsAfter=0, command=0;
};
template<class Read,class Write,class Delay,class Get,class Set>
static bool restoreUfsUniproClock(Read read,Write write,Delay delay,Get get,Set set,
                                  UfsUniproClockTrace &t)
{
  t.command=read(0x98); t.cfgBefore=t.cfgAfter=read(0x9c);
  if(t.command==0xffffffffU || t.cfgBefore==0xffffffffU || (t.command&1U)) return false;
  const uint32_t clock=t.cfgBefore&0x71fU;
  // Qualify captured parked XO/1, or our already-restored 300MHz config.
  if(clock!=1U && clock!=0x103U) return false;
  if(!get(0xd002,t.coreBefore) || !get(0x9007,t.nsBefore)) return false;
  if(t.coreBefore==0xffffffffU || t.nsBefore==0xffffffffU) return false;
  const uint32_t core=(t.coreBefore&~(0x0fff0000U|0x100U))|(300U<<16);
  const uint32_t ns=(t.nsBefore&~0x7fU)|12U;
  // Linux scale-up order: program the destination timing before raising clock.
  if(core!=t.coreBefore && !set(0xd002,core)) return false;
  if(ns!=t.nsBefore && !set(0x9007,ns)) return false;
  if(!get(0xd002,t.coreAfter) || !get(0x9007,t.nsAfter) || t.coreAfter!=core || t.nsAfter!=ns) return false;
  if(clock!=0x103U){
    write(0x98,t.command|2U);
    unsigned spin=0;
    for(;spin<1000 && (read(0x98)&0x80000000U);++spin) delay();
    if(spin==1000) return false;
    write(0x9c,(t.cfgBefore&~0x71fU)|0x103U);
    write(0x98,read(0x98)|1U);
    spin=0;
    for(;spin<1000 && (read(0x98)&1U);++spin) delay();
    if(spin==1000) return false;
    write(0x98,read(0x98)&~2U);
  }
  t.command=read(0x98); t.cfgAfter=read(0x9c);
  return !(t.command&(1U|0x80000000U)) && t.cfgAfter==((t.cfgBefore&~0x71fU)|0x103U);
}
