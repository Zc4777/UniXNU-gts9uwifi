// SPDX-License-Identifier: BSD-2-Clause-Patent
// Read-only PMIC probe through SM8550 SPMI v7 EE0 observer channels.
// No regulator writes or RW-channel access. PPID150 is the PM8550 SID1,
// candidate L17 peripheral5000; raw identity is logged before interpretation.
struct UfsRailProbe {
 uint32_t version=0,features=0,apid=0xffffffffU,map=0,status=0,valid=0;
 uint32_t bytes[7]={};
};
template<class CoreRead,class ObsRead,class ObsWrite,class Delay>
static bool sampleUfsRail(CoreRead core,ObsRead obs,ObsWrite issue,Delay delay,UfsRailProbe &t)
{
 t.version=core(0);t.features=core(4);
 if(t.version<0x70000000U || t.version>=0x80000000U || t.features==0xffffffffU) return false;
 const unsigned count=t.features&0x7ffU;
 if(!count || count>1024) return false;
 for(unsigned i=0;i<count;++i){
   const uint32_t m=core(0x2000+4*i);
   if(m && ((m>>8)&0xfffU)==0x150U){t.apid=i;t.map=m;break;}
 }
 if(t.apid==0xffffffffU) return false;
 const unsigned channel=t.apid*0x20;
 const unsigned regs[7]={4,5,8,0x40,0x41,0x45,0x46};
 for(unsigned i=0;i<7;++i){
   issue(channel,(1U<<27)|(regs[i]<<4)); // EXT_READL, one byte
   unsigned spin=0;
   for(;spin<1000;++spin){
     t.status=obs(channel+8);
     if(t.status==0xffffffffU || (t.status&0xeU)) return false;
     if(t.status&1U) break;
     delay();
   }
   if(spin==1000) return false;
   t.bytes[i]=obs(channel+0x18)&0xffU;t.valid|=1U<<i;
 }
 return true;
}
