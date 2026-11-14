from pathlib import Path
import subprocess,json,hashlib,re,os
C=Path(__file__).resolve().parents[1];R=C/'work/wifi178';P=Path.home()/'unixnu-work/UniXNU-gts9uwifi/package';U=P.parents[1]/'UniXNU';T=R/'tests';T.mkdir(parents=True,exist_ok=True)
def run(args):
 p=subprocess.run(list(map(str,args)),capture_output=True,text=True,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'});assert p.returncode==0,p.stdout+p.stderr;return p.stdout
def cpp(name,s):
 p=T/(name+'.cpp');p.write_text(s);run(['clang++','-std=c++17','-O1','-Wall','-Wextra','-Werror','-Wno-unused-function','-fsanitize=address,undefined','-I'+str(P),p,'-o',T/name]);out=run([T/name]);print(out,flush=True);return out
policy=r'''
#include <cstdint>
#include <cstdio>
#include <cassert>
#include <vector>
#include <limits>
#include "GtsWifiDmaPolicy178.h"
static std::vector<uint32_t> regs(0x100000/4);
static uint32_t r(size_t o){assert(!(o&3) && o<0x100000);return regs[o/4];}
static uint64_t q(size_t o){assert(!(o&7));return r(o)|(uint64_t(r(o+4))<<32);}
static void reset(){std::fill(regs.begin(),regs.end(),0);regs[0]=0x290406;regs[0x20/4]=0x4c017e69;regs[0x24/4]=0x60000046;regs[0x28/4]=0x5111;for(unsigned i=0;i<105;++i)regs[(0xc00+4*i)/4]=0x20000;for(unsigned i=0;i<70;++i){regs[(0x80000+i*0x1000)/4]=0xe0;regs[(0x80058+i*0x1000)/4]=0x400;}}
int main(){unsigned cases=0;GtsWifiLease178 v={};reset();
// v177: all resources of other masters remain reserved; free bank 1, slot 7.
unsigned banks[]={0,2,3,4,5,6,7};for(unsigned i=0;i<7;++i){regs[(0x800+4*i)/4]=0x80000040+i;regs[(0xc00+4*i)/4]=banks[i];}
auto before=regs;assert(!gtsWifiLease178(r,q,&v) && regs==before);assert(v.slot==7 && v.bank==1 && v.asid==256 && v.cb==0x81000);++cases;
for(size_t o:{size_t(0),size_t(0x48),size_t(0xc00),v.cb+0x1000,size_t(0x80000),v.cb+0x20}){assert(!gtsWifiWrite178(v,o));++cases;}
assert(gtsWifiWrite178(v,v.cb+0x20,true) && !gtsWifiWrite178(v,v.cb+0x30,true));++cases;
for(unsigned bits:{1u,4u,0x400u}){reset();regs[0]^=bits;before=regs;assert(gtsWifiLease178(r,q,&v)==-2 && regs==before);++cases;}
reset();regs[0x48/4]=1;assert(gtsWifiLease178(r,q,&v)==-2);++cases;
reset();regs[0x20/4]|=256;assert(gtsWifiLease178(r,q,&v)==-2);++cases;
reset();regs[0x800/4]=0x80001401;assert(gtsWifiLease178(r,q,&v)==-4);++cases;
reset();regs[0x800/4]=0x80011400;assert(gtsWifiLease178(r,q,&v)==-4);++cases;
reset();for(unsigned i=0;i<105;++i)regs[(0x800+4*i)/4]=1;assert(gtsWifiLease178(r,q,&v)==-5);++cases;
reset();for(unsigned i=0;i<22;++i)regs[(0x80020+0x1000*i)/4]=0x1000;assert(gtsWifiLease178(r,q,&v)==-5);++cases;
reset();regs[0x80058/4]=2;assert(!gtsWifiLease178(r,q,&v) && v.bank==1);++cases;
reset();regs[0x80024/4]=256u<<16;assert(!gtsWifiLease178(r,q,&v) && v.bank==1 && v.asid==257);++cases;
reset();regs[0x24/4]=0x60000081;assert(gtsWifiLease178(r,q,&v)==-3);++cases;
assert(gtsWifiDmaRange178(0x10000000,1) && gtsWifiDmaRange178(0x17ffffff,1));++cases;
assert(!gtsWifiDmaRange178(0x10000000,0) && !gtsWifiDmaRange178(0x0fffffff,1) && !gtsWifiDmaRange178(0x18000000,1));++cases;
assert(!gtsWifiDmaRange178(UINT64_MAX,4096) && !gtsWifiDmaRange178(0x10000000,SIZE_MAX) && !gtsWifiDmaRange178(0x17ffffff,2));++cases;
printf("PASS178 %u DMA lease/range/write-boundary cases; read-only selection, no masked/retained context reuse\n",cases);
}
'''
results={'dma_policy':cpp('dma-policy178',policy)}
s=(P/'GtsWifiRuntime178.cpp').read_text();allocator=s[s.index('constexpr unsigned kArenaBlocks'):s.index('uint64_t nowNs()')];config=s[s.index('bool findCaps()'):s.index('int msiTarget(')];config=re.sub(r'__asm__ volatile\("dsb sy"\s*:::\s*"memory"\);','',config)
prefix=r'''
#include <cstdint>
#include <cstdio>
#include <cassert>
#include <cstdlib>
#include <cstring>
#include <vector>
#include <random>
#include <algorithm>
static void kprintf(const char *,...){}
static void *IOMallocData(size_t n){return malloc(n);}static void IOFreeData(void *p,size_t){free(p);}
static void gts_wifi_dma_sync178(uint64_t b,size_t n,int){assert(n && b>=0x10000000 && b+n<=0x18000000);}
volatile uint32_t *cfg;uint32_t pcieCap,msiCap;
'''
tail=r'''
static void check(){uint64_t cursor=4096,used=4096;assert(gArena.count<=kArenaBlocks);for(unsigned i=0;i<gArena.count;++i){auto b=gArena.blocks[i];assert(b.off==cursor && b.size && !(b.off&63) && !(b.size&63));cursor+=b.size;if(b.used)used+=b.size;if(i && !b.used)assert(gArena.blocks[i-1].used);}assert(cursor==gArena.bytes && used==gArena.used);}
int main(){std::vector<uint8_t> memory(128u<<20);gArena.va=memory.data();gArena.iova=0x10000000;gArena.bytes=memory.size();gArena.blocks=new Arena::Block[kArenaBlocks];gArena.blocks[0]={4096,uint32_t(memory.size()-4096),false};gArena.count=1;gArena.used=gArena.peak=4096;
struct A{void *p;size_t n;};std::vector<A> active;std::mt19937 random(178);unsigned allocations=0;
for(unsigned i=0;i<10000;++i){if(!active.empty() && ((random()%3)==0 || active.size()>100)){unsigned at=random()%active.size();arenaFree(active[at].p);active.erase(active.begin()+at);}else{size_t n=(random()%(2u<<20))+1;uint64_t bus=0;void *p=arenaAlloc(n,&bus);if(p){assert(bus==pDmaMap(p,n,0));assert(pDmaMap(p,gArena.bytes,0)==0);unsigned alignment=64;if(n>=4096){alignment=4096;while(alignment<n)alignment*=2;}assert(!(bus&(alignment-1)));active.push_back({p,n});++allocations;}}check();}
for(auto a:active)arenaFree(a.p);check();assert(gArena.count==1 && gArena.used==4096);
uint64_t b=42;assert(!arenaAlloc(0,&b) && !arenaAlloc(SIZE_MAX,&b) && b==42);assert(!pDmaMap(memory.data()-0,0,0));assert(!pDmaMap(memory.data()+memory.size()-1,2,0));
uint32_t cs[1024]={};cfg=cs;cs[0x34/4]=0x40;cs[0x40/4]=0x6010;cs[0x60/4]=5;assert(findCaps() && pcieCap==0x40 && msiCap==0x60);
uint32_t v=0;assert(!cfgWrite(0x80000010,2,0xabcd) && !cfgRead(0x80000010,2,&v) && v==0xabcd);assert(cfgRead(0x1000,4,&v)==-1 && cfgWrite(0xfff,2,1)==-1 && cfgRead(0,3,&v)==-1 && cfgRead(0,4,nullptr)==-1);cs[0x60/4]=0x6005;assert(!findCaps());cs[0x34/4]=0x41;assert(!findCaps());
printf("PASS178 actual adapter allocator %u allocations/10000 mixed operations, complete coalescing and config bounds/cycle rejection\n",allocations);
}
'''
results['allocator_config']=cpp('adapter178',prefix+allocator+config+tail)
# Full generic SMMU programming/stream tests from the exact consuming kit.
K=U/'kits/ArmSmmu4K';sources=[p for p in sorted(K.glob('ArmSmmu4K*.c')) if p.name!='ArmSmmu4KMmio.c']
for name in ['test_tables','test_program','test_streams']:
 source=K/(name+'.c')
 if name=='test_program':
  source=T/'test_program_host.c';text=(K/'test_program.c').read_text().replace('    direct_adapter();','    /* Native MMIO adapter excluded on this x86 host. */').replace(' and direct AArch64 adapter memory checks',' (direct AArch64 MMIO adapter excluded)');source.write_text(text)
 exe=T/name;run(['clang','-std=c11','-O1','-fsanitize=address,undefined','-I'+str(K),source,*sources,'-o',exe]);results[name]=run([exe]);print(name,results[name].strip(),flush=True)
(T/'host-tests178.json').write_text(json.dumps(dict(passed=True,hardware=False,results=results,source_sha256={n:hashlib.sha256((P/n).read_bytes()).hexdigest() for n in ['GtsWifiDmaPolicy178.h','GtsWifiDma178.cpp','GtsWifiRuntime178.cpp']}),indent=2))
