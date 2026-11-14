from pathlib import Path
import subprocess,json,hashlib
C=Path(__file__).resolve().parents[1];R=C/'work/charge-only-v174';D=Path.home()/'unixnu-work/UniXNU-gts9uwifi'
s=(D/'package/GtsBattery167.cpp').read_text();body=s[s.index('    bool sourceVoltage('):s.index('    bool measurement(')]
code=r'''#include <cassert>
#include <cstdint>
#include <cstddef>
#include <map>
#include <vector>
#include <cstdio>
static std::map<unsigned,uint8_t> regs;
static std::vector<std::pair<unsigned,unsigned>> writes;
static unsigned restored=0,waited=0,fail=0;
static void IODelay(unsigned us){waited+=us;}
struct Bus {
    volatile uint32_t *directPins=(volatile uint32_t*)1;
    bool acquire(volatile uint32_t*){return fail!=100;}
    void restore(){++restored;}
    bool read(unsigned a,uint8_t reg,uint8_t *p,size_t n){assert(a==0x63);if(reg==fail)return false;for(unsigned i=0;i<n;++i)p[i]=regs[reg+i];return true;}
    bool write(unsigned a,uint8_t reg,uint8_t v){assert(a==0x63 && reg==0x1c);if(reg==fail)return false;regs[reg]=v;writes.push_back({reg,v});return true;}
'''+body+r'''};
static void reset(){regs={{0x2b,0x11},{0x10,0},{0x0a,0x20},{0x1c,0x80},{0x1e,28},{0x1f,64}};writes.clear();restored=waited=fail=0;}
int main(){unsigned cases=0;Bus b;unsigned mv=0,pump=0;
reset();assert(b.sourceVoltage(mv,pump) && mv==5000 && pump==0 && restored==1 && waited==20000);assert(regs[0x1c]==0x80 && writes.size()==2);++cases;
reset();regs[0x1c]=0x83;assert(b.sourceVoltage(mv,pump) && writes.empty() && waited==0);++cases;
for(unsigned r:{0x2bu,0x10u,0x0au,0x1cu,0x1eu}){reset();fail=r;assert(!b.sourceVoltage(mv,pump) && restored==1 && regs[0x1c]==0x80);++cases;}
reset();regs[0x10]=4;assert(!b.sourceVoltage(mv,pump) && writes.empty());++cases;
reset();regs[0x0a]=0;assert(!b.sourceVoltage(mv,pump) && writes.empty());++cases;
reset();b.directPins=nullptr;assert(!b.sourceVoltage(mv,pump) && writes.empty() && restored==0);++cases;
printf("PASS173 %u exact ADC transport cases:5V decode, pump ownership, limited ADC writes, restore and read failures\n",cases);
}
'''
p=R/'tests/vbus174.cpp';p.write_text(code)
subprocess.run(['clang++','-std=c++17','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',str(p),'-o','/tmp/vbus174'],check=True)
out=subprocess.check_output(['/tmp/vbus174'],text=True);print(out)
(R/'tests/vbus174-host.json').write_text(json.dumps(dict(passed=True,result=out,source_sha256=hashlib.sha256(s.encode()).hexdigest(),hardware=False),indent=2))
