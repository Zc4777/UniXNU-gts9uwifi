#include <cassert>
#include <map>
#include <tuple>
#include <vector>
#include <cstdio>
#include "GtsCharge173.h"
struct Bus {
    std::map<unsigned,uint8_t> r{{0x4913,0xa0},{0x4915,0x80},{0x4918,0x86},{0x2507,4}};
    std::vector<std::tuple<unsigned,unsigned,unsigned>> writes;
    uint16_t temp=6000; // independently decoded as34.2 C
    bool tempOk=true;unsigned failReg=0,waited=0;
    unsigned mv=5000,pump=0;bool adcOk=true;
    bool read(unsigned a,uint8_t reg,uint8_t *out,size_t n){assert(n==1);if((a<<8|reg)==failReg)return false;*out=r[a<<8|reg];return true;}
    bool write(unsigned a,uint8_t reg,uint8_t v){if((a<<8|reg)==failReg)return false;r[a<<8|reg]=v;writes.push_back({a,reg,v});return true;}
    bool measurement(uint8_t reg,uint16_t &v){assert(reg==7);v=temp;return tempOk;}
    void wait(unsigned us){waited+=us;}
    bool sourceVoltage(unsigned &v,unsigned &p){v=mv;p=pump;return adcOk;}
};
static int run(GtsCharge173 &c,Bus &b,unsigned st1=1,unsigned st2=0,unsigned mode=5,unsigned soc=50*256){unsigned src,limit;int temp;uint8_t q4;return c.poll(b,soc,st1,st2,mode,src,limit,temp,q4);}
int main(){unsigned cases=0;
    for(unsigned type: {0u,1u,2u,4u,8u,0x10u,0x20u,0x40u,0x80u,5u,6u,10u}){
        Bus b;GtsCharge173 c;b.r[0x2507]=type;assert(run(c,b)==7);
        unsigned ma=(type&8)?1500:(type&3)?500:(type&0xf4)?1500:500;
        assert(b.r[0x4913]==0xa8 && b.r[0x4915]==(0x80|(ma-100)/25));
        assert(b.r[0x4918]==(ma==500?32:96));
        assert((b.writes.front()==std::tuple<unsigned,unsigned,unsigned>(0x49,0x15,0x90)));
        assert(b.waited==(ma==1500?4000:0));
        auto n=b.writes.size();assert(run(c,b)==6 && b.writes.size()==n);
        assert(run(c,b,0)==0 && b.r[0x4913]==0xa0);++cases;
    }
    for(unsigned mode: {0u,1u,7u,9u,15u}){Bus b;GtsCharge173 c;run(c,b,1,0,mode);assert(b.writes.empty());++cases;}
    {Bus b;GtsCharge173 c;b.r[0x4913]=0xa8;assert(run(c,b)==5 && b.writes.empty());++cases;}
    {Bus b;GtsCharge173 c;assert(run(c,b,1,0x20,5,95*256)==4 && b.writes.empty());++cases;}
    {Bus b;GtsCharge173 c;b.tempOk=false;assert(run(c,b)==-3 && b.writes.empty());++cases;}
    {Bus b;GtsCharge173 c;b.temp=0xffff;assert(run(c,b)==-3 && b.writes.empty());++cases;}
    {Bus b;GtsCharge173 c;assert(run(c,b)==7);b.temp=9000;assert(run(c,b)==3 && !(b.r[0x4913]&8));b.temp=7000;assert(run(c,b)==3);b.temp=6000;assert(run(c,b)==7);++cases;}
    {Bus b;GtsCharge173 c;b.temp=500;assert(run(c,b)==3 && !(b.r[0x4913]&8));++cases;}
    {Bus b;GtsCharge173 c;assert(run(c,b)==7);b.tempOk=false;assert(run(c,b)==-3 && !(b.r[0x4913]&8));++cases;}
    for(unsigned reg: {0x4913u,0x4915u,0x4918u,0x2507u}){Bus b;GtsCharge173 c;b.failReg=reg;assert(run(c,b)<0 && !(b.r[0x4913]&8));++cases;}
    {Bus b;GtsCharge173 c;assert(run(c,b)==7);b.failReg=0x2507;assert(run(c,b)==-6 && !(b.r[0x4913]&8));++cases;}
    {Bus b;GtsCharge173 c;b.r[0x2505]=0xa2;b.r[0x2506]=0xc9;assert(run(c,b)==7);assert(b.r[0x2505]==0xa0 && b.r[0x2506]==0x40 && c.usbRestores==1);++cases;}
    {Bus b;GtsCharge173 c;b.r[0x2505]=2;b.r[0x2506]=0x89;run(c,b,1,0,7);assert(b.writes.empty() && b.r[0x2506]==0x89);++cases;}
    {Bus b;GtsCharge173 c;b.failReg=0x2506;assert(run(c,b)==-12 && !(b.r[0x4913]&8));++cases;}
    for(unsigned mv:{0u,4400u,6000u,9000u,11000u}){Bus b;GtsCharge173 c;b.mv=mv;assert(run(c,b)==8 && !(b.r[0x4913]&8));++cases;}
    {Bus b;GtsCharge173 c;b.pump=4;assert(run(c,b)==8 && !(b.r[0x4913]&8));++cases;}
    {Bus b;GtsCharge173 c;b.adcOk=false;assert(run(c,b)==8 && !(b.r[0x4913]&8));++cases;}
    {Bus b;GtsCharge173 c;assert(run(c,b)==7);b.mv=11000;assert(run(c,b)==8 && !(b.r[0x4913]&8));++cases;}
    assert(GtsCharge173::dieTemperature(6000)==342 && GtsCharge173::dieTemperature(0x8000|6000)==-342);
    printf("PASS173 %u production charging policy cases, ordered writes/readbacks, source limits, stop/hysteresis and I2C failures\n",cases);
}
