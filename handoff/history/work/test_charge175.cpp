#include "GtsCharge175.h"
#include <cassert>
#include <map>
#include <vector>
#include <cstdio>
struct Bus {
    std::map<unsigned,uint8_t> r{{0x4913,0x64},{0x4915,0x10},{0x4918,0x20},{0x2505,0},{0x2506,0},{0x2507,2},{0x3328,0x11}};
    unsigned mv=5000,pump=1,fail=0,writes=0;uint16_t temperature=5262;
    bool sourceVoltage(unsigned &v,unsigned &p){v=mv;p=pump;return fail!=100;}
    bool measurement(uint8_t a,uint16_t &v){assert(a==7);v=temperature;return fail!=101;}
    bool read(unsigned a,uint8_t reg,uint8_t *v,unsigned n){unsigned k=(a<<8)|reg;if(k==fail)return false;assert(n==1);*v=r[k];return true;}
    bool write(unsigned a,uint8_t reg,uint8_t v){unsigned k=(a<<8)|reg;assert(a==0x49 || (a==0x25 && (reg==5 || reg==6)));if(k==fail)return false;r[k]=v;++writes;return true;}
};
unsigned source,limit;int temp;uint8_t q4;
int run(GtsCharge175 &c,Bus &b,unsigned st1=1,unsigned st2=8,unsigned mode=5,unsigned soc=2560){return c.poll(b,soc,st1,st2,mode,source,limit,temp,q4);}
void settle(GtsCharge175 &c,Bus &b){for(unsigned i=0;i<20;++i){int rc=run(c,b);assert(rc==6 || rc==7);}}
int main(){unsigned cases=0;
    for(unsigned cc=0;cc<256;++cc){unsigned a=GtsCharge175::advertised(cc);assert(a<=3000);assert((cc&7)==1 || a==0);++cases;}
    {Bus b;GtsCharge175 c;settle(c,b);assert(limit==3000 && c.fastMa==2100 && b.r[0x4915]==0x74 && (b.r[0x4913]&8));++cases;}
    {Bus b;GtsCharge175 c;b.r[0x3328]=9;settle(c,b);assert(limit==1500);++cases;}
    {Bus b;GtsCharge175 c;b.r[0x3328]=1;settle(c,b);assert(limit==500);++cases;}
    for(unsigned cc:{0u,1u})for(unsigned type:{0u,2u,8u,4u}){Bus b;GtsCharge175 c;b.r[0x3328]=cc;b.r[0x2507]=type;settle(c,b);assert(limit==(type==8?1500:type==4?1800:500));++cases;}
    {Bus b;GtsCharge175 c;assert(run(c,b)==7 && limit==500);assert(run(c,b)==7 && limit==750);settle(c,b);b.r[0x3328]=1;assert(run(c,b)==7 && limit==500);++cases;}
    {Bus b;GtsCharge175 c;settle(c,b);b.fail=0x3328;assert(run(c,b)==7 && limit==500);++cases;}
    {Bus b;GtsCharge175 c;settle(c,b);b.r[0x3328]=2;assert(run(c,b)==2 && !(b.r[0x4913]&8));++cases;}
    {Bus b;GtsCharge175 c;b.r[0x2505]=0x82;b.r[0x2506]=0xc9;assert(run(c,b)==9);assert(b.r[0x2505]==0x80 && b.r[0x2506]==0x40);settle(c,b);assert(limit==3000);++cases;}
    {Bus b;GtsCharge175 c;b.r[0x2506]=0x92;assert(run(c,b)==2 && b.writes==0);++cases;}
    for(unsigned mv:{0u,4499u,5501u,9000u}){Bus b;GtsCharge175 c;b.mv=mv;assert(run(c,b)==8 && b.writes==0);++cases;}
    {Bus b;GtsCharge175 c;settle(c,b);b.pump=4;assert(run(c,b)==8 && !(b.r[0x4913]&8));++cases;}
    {Bus b;GtsCharge175 c;settle(c,b);assert(run(c,b,0)==0 && !c.pathReady && !(b.r[0x4913]&8));++cases;}
    {Bus b;GtsCharge175 c;settle(c,b);assert(run(c,b,1,8,7)==0 && !(b.r[0x4913]&8));++cases;}
    {Bus b;GtsCharge175 c;settle(c,b);b.temperature=8000;assert(run(c,b)==3 && !(b.r[0x4913]&8));b.temperature=7000;assert(run(c,b)==3);b.temperature=5262;assert(run(c,b)==7);++cases;}
    {Bus b;GtsCharge175 c;settle(c,b);b.temperature=7200;assert(run(c,b)==7 && c.fastMa==500 && limit==3000);++cases;}
    {Bus b;GtsCharge175 c;settle(c,b);b.mv=4600;assert(run(c,b)==7 && limit==2750 && c.cooldown==30);b.mv=5000;assert(run(c,b)==6 && limit==2750);++cases;}
    for(unsigned failure:{100u,101u,0x4918u,0x2507u}){Bus b;GtsCharge175 c;settle(c,b);b.fail=failure;assert(run(c,b)<0 || c.lastResult==8 || !(b.r[0x4913]&8));assert(!(b.r[0x4913]&8));++cases;}
    {Bus b;GtsCharge175 c;assert(run(c,b,1,0x20,5,95*256)==4 && b.writes==0);++cases;}
    printf("PASS175 %u charger cases: Rp, ramp, stale advertisements, BC1.2, voltage droop, thermal hysteresis, detach and I2C failures\n",cases);
}
