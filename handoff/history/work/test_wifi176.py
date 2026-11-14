from pathlib import Path
import subprocess,json,hashlib
C=Path(__file__).resolve().parents[1];R=C/'work/wifi176';P=Path.home()/'unixnu-work/UniXNU-gts9uwifi/package';s=(P/'AdspProbe.cpp').read_text();a=s.index('bool wlanWrite176(');z=s.index('void adspThread(',a)
fixture=r'''
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cassert>
#include <map>
#include <vector>
#include <utility>
#include "QcomRpmh.h"
#include "QcomQmp.h"
#include "GtsWifiPower176.h"
static constexpr uint32_t kRscTcs=0xd00,kCmdDbSize=0x20000;
static int gTcs=1,gRsc=0;static QcomRscLayout gLayout;
static bool gHandedOver=true,dbOk=true,timeout=false,ack=true;
static uint32_t gRscDone=0,gRscIrqBits=2;static QcomQmp gQmp;
static std::map<uint32_t,uint32_t> regs;static std::vector<std::pair<uint32_t,uint32_t>> mutations,requests;
static unsigned qmpCount=0,failMsg=0;static int missing=-1;static bool duplicate=false;
static void *IOMallocData(unsigned n){return calloc(1,n);}static void IOFreeData(void *p,unsigned){free(p);}
static bool readCmdDb(uint8_t *){return dbOk;}
static void kprintf(const char *,...){}
static uint32_t rd(int,uint32_t o){return regs[o];}
static void wr(int,uint32_t o,uint32_t v){
    mutations.push_back({o,v});regs[o]=v;
    uint32_t b=kRscTcs+gLayout.tcs_stride;
    assert(o==kRscTcs+gLayout.irq_clear || (o>=b && o<b+672));
    if(o==kRscTcs+gLayout.irq_clear){assert(v==2);regs[kRscTcs+gLayout.irq_status]&=~2u;}
    if(o==b+gLayout.control && v==0x1010000){requests.push_back({regs[b+gLayout.cmd_addr],regs[b+gLayout.cmd_data]});regs[b+gLayout.status]=timeout?0:1;if(!timeout){gRscDone|=2;regs[kRscTcs+gLayout.irq_status]|=2;}}
}
template<class F>bool waitUntil(unsigned,F done){return ack && done();}
extern "C" int qcom_cmd_db_find(const uint8_t *,size_t,const char *name,QcomRpmhResource *r){
    if(!strcmp(name,"SN7")){r->address=0x50000;r->levels[0]=1000;r->levels[1]=0;r->levels[2]=16;r->level_count=3;return 0;}
    for(unsigned i=0;i<7;++i)if(!strcmp(name,gtsWlanRails176[i].name)){if(int(i)==missing)return -1;r->address=0x40000+(duplicate?0:i)*0x100;return 0;}return -1;
}
extern "C" int qcom_qmp_send(QcomQmp *q,const char *text){assert(strlen(text)<QCOM_QMP_MESSAGE);assert(q->state==QcomQmpOpen);if(++qmpCount==failMsg)return QcomQmpBusy;q->state=QcomQmpSending;return q->state;}
extern "C" int qcom_qmp_step(QcomQmp *q){if(ack)q->state=QcomQmpOpen;return q->state;}
extern "C" void qcom_qmp_abandon(QcomQmp *q){q->state=QcomQmpOpen;}
'''+s[a:z]+r'''
static void reset(){regs.clear();mutations.clear();requests.clear();qmpCount=failMsg=0;missing=-1;duplicate=false;gTcs=1;gHandedOver=dbOk=ack=true;timeout=false;gRscDone=0;gQmp.state=QcomQmpOpen;gLayout=qcom_rsc_layout(0x30000);regs[kRscTcs+gLayout.tcs_stride+gLayout.status]=1;}
int main(){unsigned cases=0;
reset();regs[kRscTcs+gLayout.irq_status]=4;assert(wlanConfigure176()==0);assert(qmpCount==13 && requests.size()==22);assert(regs[kRscTcs+gLayout.irq_status]==4);for(unsigned i=0;i<7;++i){assert(requests[3*i]==std::make_pair(0x40008+i*0x100,7u));assert(requests[3*i+1]==std::make_pair(0x40000+i*0x100,gtsWlanRails176[i].mv));assert(requests[3*i+2]==std::make_pair(0x40004+i*0x100,1u));}assert(requests[21].first==0x50000 && (requests[21].second&0x60000000)==0x60000000);++cases;
for(unsigned i=0;i<7;++i){reset();missing=i;assert(wlanConfigure176()==-3 && qmpCount==0 && mutations.empty());++cases;}
reset();duplicate=true;assert(wlanConfigure176()==-3 && mutations.empty() && qmpCount==0);++cases;
reset();dbOk=false;assert(wlanConfigure176()==-3 && mutations.empty());++cases;
reset();gHandedOver=false;assert(wlanConfigure176()==-1 && mutations.empty());++cases;
for(unsigned i=1;i<=13;++i){reset();failMsg=i;assert(wlanConfigure176()==-4 && mutations.empty());++cases;}
reset();ack=false;assert(wlanConfigure176()==-5 && mutations.empty());++cases;
reset();timeout=true;assert(wlanConfigure176()==-6);unsigned n=mutations.size();assert(!wlanWrite176(0x40000,1000) && mutations.size()==n);assert(regs[kRscTcs+672+gLayout.control]==0x1010000);++cases;
reset();gTcs=2;assert(!wlanWrite176(0x40000,1000) && mutations.empty());++cases;
reset();uint32_t b=kRscTcs+2*672;regs[b+gLayout.cmd_msgid]=0x10108;regs[b+gLayout.cmd_addr]=0x40000;regs[b+gLayout.cmd_data]=1200;assert(wlanConfigure176()==-7 && mutations.empty() && qmpCount==0);++cases;
printf("PASS176 %u exact owner-side power cases; 13 PDC messages, 21 rail writes plus SN7, independent IRQ preservation, no writes on invalid input and no replay after timeout\n",cases);
}
'''
p=R/'tests/wlan-owner176.cpp';p.write_text(fixture)
subprocess.run(['clang','-c','-std=c11','-fsanitize=address,undefined','-Dqcom_cmd_db_find=fixture_real_cmd_db_find','-I'+str(P),P/'QcomRpmh.c','-o','/tmp/wifi-rpmh176.o'],check=True)
subprocess.run(['clang++','-std=c++17','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-I'+str(P),p,'/tmp/wifi-rpmh176.o','-o','/tmp/wlan-owner176'],check=True)
out=subprocess.check_output(['/tmp/wlan-owner176'],text=True);print(out)
(R/'tests/wlan-owner176.json').write_text(json.dumps(dict(passed=True,hardware=False,result=out,source_sha256=hashlib.sha256((P/'AdspProbe.cpp').read_bytes()).hexdigest()),indent=2))
probe=(P/'WifiProbe.cpp').read_text()
for forbidden in ['native_ufs_extra','smmuBypass','nw_wifi_start','endpointProbe(','0x2c00','d[kCommand / 4] |= 0x6']:assert forbidden not in probe,forbidden
assert '0x110717cbu' in probe and 'gts_wifi_power176' in probe and 'native_wifi_stats[0]=-12;return;' in probe
print('PASS176 probe source gates: no DMA, firmware loading, SMMU SID routing or endpoint bus-master enable')
