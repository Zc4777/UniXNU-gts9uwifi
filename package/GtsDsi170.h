// SPDX-License-Identifier: GPL-2.0-only
// Qualcomm DSI embedded command FIFO (dsi_ctrl_hw_cmn_kickoff_fifo_command),
// Samsung ANA38407 DCS brightness encoding from the SM-X910 Linux panel driver.
#pragma once
#include <stdint.h>
#include <stddef.h>
struct GtsDsi170 {
    void *context;
    uint32_t (*read)(void *,uint32_t);
    void (*write)(void *,uint32_t,uint32_t);
    void (*delay)(void *,unsigned);
};
static inline uint32_t gtsBrightness170(uint32_t value) {return value>2047?2047:value;}
static inline void gtsBrightnessPacket170(uint32_t level,uint32_t out[2]) {
    level=gtsBrightness170(level);
    out[0]=0xc0390003; // long DCS write, VC0, word count3, last packet
    out[1]=0xff000051u | ((level>>8)<<8) | ((level&255)<<16);
}
// Returns 0 only after command DMA completion. Does not alter panel timing,
// MDP triggers, PHY, clocks, DSI video engine or any framebuffer address.
static __attribute__((noinline)) int gtsDsiTransfer170(const GtsDsi170 &io,const uint32_t *words,unsigned count,bool reply,uint32_t *received) {
    const auto rd=[&](uint32_t reg){return io.read(io.context,reg);};
    const auto wr=[&](uint32_t reg,uint32_t value){io.write(io.context,reg,value);};
    if(!words || !count || count>8 || (rd(4)&5)!=5 || (rd(8)&2) || rd(0x15c))return -1;
    const uint32_t dma=rd(0x3c),trigger=rd(0x84),length=rd(0x4c),irq=rd(0x110);
    // Preserve interrupt masks; only DMA_DONE's W1C status is acknowledged.
    wr(0x110,(irq&0x02aaaaaa)|1);
    if(reply) {wr(0x1d4,1);wr(0x1d4,0);}
    wr(0x1ec,1);io.delay(io.context,1);wr(0x1ec,0);
    wr(0x15c,0x30006);
    for(unsigned i=0;i<count;++i)wr(0x17c,words[i]);
    if(count&1)wr(0x17c,0);
    // Embedded, non-broadcast, high-speed command as required by ANA38407.
    wr(0x3c,(dma&~((1u<<31)|(1u<<30)|(1u<<29)|(1u<<26)|(1u<<24)))|(1u<<28));
    wr(0x84,(trigger&~7u)|4u); // DMA software trigger; MDP and TE preserved
    wr(0x4c,count*4);wr(0x90,1);
    int result=-2;
    for(unsigned i=0;i<2000;++i) {
        if(rd(0x110)&1) {result=0;break;}
        io.delay(io.context,10);
    }
    if(!result && reply && received)*received=rd(0x6c);
    wr(0x110,(irq&0x02aaaaaa)|1);
    wr(0x15c,0);wr(0x1ec,1);io.delay(io.context,1);wr(0x1ec,0);
    wr(0x4c,length);wr(0x84,trigger);wr(0x3c,dma);
    return result;
}
static __attribute__((noinline)) int gtsDsiReadBrightness170(const GtsDsi170 &io,uint32_t *level) {
    const uint32_t maxReturn=0x80370002,readBrightness=0xa0060052;
    uint32_t value=0;
    int rc=gtsDsiTransfer170(io,&maxReturn,1,false,nullptr);
    if(!rc)rc=gtsDsiTransfer170(io,&readBrightness,1,true,&value);
    if(rc)return rc;
    if((value>>24)!=0x22)return -3; // DCS short response, two bytes
    const uint32_t decoded=(value>>8)&0xffff;
    if(decoded>2047)return -4;
    *level=decoded;return 0;
}
