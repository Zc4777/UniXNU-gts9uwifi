#pragma once
// SPDX-License-Identifier: BSD-2-Clause-Patent
// SM-X910 board: cmd-db 81c60000, apps RSC DRV2 17a20000, TCS offset d00.
// Derived from the locally hardware-verified UfsRpmhPower.h; only board-DT L12B/L14B are accepted.
struct GtsPowerTrace55 {
 unsigned rail=0; uint32_t dbVersion=0,magic=0,address=0,rscId=0,config=0,slot=0xffffffffU;
 uint32_t phase=0,vote=0,irq=0,command=0,guard=0,enabled=0,control=0,index=0xffffffffU,tcsStatus=0;
};
template<class Read>
static bool findGtsPowerResource55(Read read,unsigned rail,GtsPowerTrace55 &t)
{
 if(rail!=12 && rail!=14)return false;t.rail=rail;
 t.dbVersion=read(0);t.magic=read(4);
 if(t.magic!=0x0c0330dbU || !t.dbVersion || t.dbVersion==0xffffffffU) return false;
 uint32_t found=0;
 for(unsigned i=0;i<8;++i){
   const unsigned h=8+16*i;
   const uint32_t first=read(h),second=read(h+4);
   const unsigned slave=first&0xffffU,offset=first>>16,count=second>>16;
   if(!slave) break;
   if(slave!=4) continue; // Linux cmd-db.h: ARC=3, VRM=4, BCM=5
   if((offset&3U) || offset>0x20000U-144U || count>(0x20000U-144U-offset)/24U) return false;
   for(unsigned j=0;j<count;++j){
     const unsigned e=144+offset+24*j;
     if(read(e)!=0x626f646cU || read(e+4)!=(rail==12?0x00003231U:0x00003431U)) continue; // ldob12/ldob14, zero-padded
     const uint32_t address=read(e+16);
     if(!address || (address&15U) || address>=0x100000U || ((address>>16)&15U)!=4 || found) return false;
     found=address;
   }
 }
 t.address=found;return found!=0;
}
// Polled ACTIVE-only votes. Never borrow sleep/wake slots. Require DRV2 v3,
// idle active slots0..2, no pending completion and no enabled IRQ for our slot.
// A timed-out vote keeps its command storage intact; the caller must stop.
template<class Read,class Write,class Delay>
static bool restoreGtsTouchPower55(Read read,Write write,Delay delay,GtsPowerTrace55 &t)
{
 if((t.rail!=12 && t.rail!=14) || !t.address || t.address>=0x100000U || (t.address&15U) || ((t.address>>16)&15U)!=4) return false;
 t.phase=1;t.rscId=read(0);t.config=read(0xc);
 if(((t.rscId>>16)&0xffU)!=3 || t.config==0xffffffffU ||
    ((t.config>>12)&0x3fU)<7 || ((t.config>>27)&0x1fU)<3 || ((t.config>>27)&0x1fU)>16) return false;
 const unsigned base=0xd00,stride=672;
 for(unsigned i=0;i<3;++i){
   const unsigned b=base+stride*i;
   t.guard=10+i;t.enabled=read(b+0x2c);t.control=read(b+0x24);
   if(t.enabled!=0 || (t.control&0x01010000U)) return false;
 }
 t.guard=20;t.irq=read(base+4);
 if(t.irq==0xffffffffU || (t.irq&7U)) return false;
 t.guard=21;const uint32_t irqEnable=read(base);t.enabled=irqEnable;
 if(irqEnable==0xffffffffU) return false;
 for(unsigned i=0;i<3;++i)if(!(irqEnable&(1U<<i))){t.slot=i;break;}
 if(t.slot==0xffffffffU) return false;
 const unsigned b=base+stride*t.slot,bit=1U<<t.slot;
 const unsigned capacity=(t.config>>27)&0x1fU;
 unsigned nextIndex=0;
 t.tcsStatus=read(b+0x28);
 if(!t.tcsStatus || t.tcsStatus==0xffffffffU) return false;
 auto checked=[&](unsigned off,uint32_t value){write(off,value);return read(off)==value;};
 const uint32_t addresses[3]={t.address,t.address+8,t.address+4};
 const uint32_t values[3]={t.rail==12?1800u:3200u,7,1}; // Board DT millivolts, PMIC5 HPM, enable; never disable shared rails
 for(unsigned i=0;i<3;++i){
   t.phase=2;t.vote=i;t.guard=30;
   // Never reuse a command whose status could be stale. Each vote uses a
   // different, previously unissued command with ISSUED/COMPL both clear.
   for(;nextIndex<capacity;++nextIndex){
     const uint32_t old=read(b+0x40+24*nextIndex);
     if(old!=0xffffffffU && !(old&0x10100U)) break;
   }
   if(nextIndex>=capacity) return false;
   t.index=nextIndex++;
   const unsigned cmd=24*t.index;
   const uint32_t cmdBit=1U<<t.index;
   if(!checked(b+0x24,0) || !checked(b+0x2c,0) || !checked(b+0x20,0) ||
      !checked(b+0x34+cmd,0x10108U) || !checked(b+0x38+cmd,addresses[i]) ||
      !checked(b+0x3c+cmd,values[i])) return false;
   t.command=read(b+0x40+cmd);
   if(t.command==0xffffffffU || (t.command&0x10100U)) return false;
   if(!checked(b+0x2c,cmdBit) || !checked(b+0x24,0x10000U)) return false;
   t.phase=3;write(b+0x24,0x1010000U);
   unsigned spin=0;
   for(;spin<10000;++spin){
     t.irq=read(base+4);t.command=read(b+0x40+cmd);t.tcsStatus=read(b+0x28);
     if(t.irq==0xffffffffU || t.command==0xffffffffU || t.tcsStatus==0xffffffffU) return false;
     // IRQ_STATUS is masked on this hardware. Fresh command completion and
     // idle TCS qualify the polled response without enabling external IRQs.
     if((t.command&0x10100U)==0x10100U && t.tcsStatus) break;
     delay();
   }
   if(spin==10000) return false;
   t.phase=4;
   if(!checked(b+0x24,0x10000U) || !checked(b+0x24,0) || !checked(b+0x2c,0)) return false;
   if(read(base+4)&bit){write(base+8,bit);if(read(base+4)&bit) return false;}
 }
 t.phase=5;t.guard=0;return true;
}
