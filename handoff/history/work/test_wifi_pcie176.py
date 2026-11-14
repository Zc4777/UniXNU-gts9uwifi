from pathlib import Path
import subprocess,json,hashlib,re
C=Path(__file__).resolve().parents[1];R=C/'work/wifi176';P=Path.home()/'unixnu-work/UniXNU-gts9uwifi/package'
probe=(P/'WifiProbe.cpp').read_text();probe='\n'.join(l for l in probe.splitlines() if not l.startswith('#include <') and l!='#include "BootResetCore.h"')
br=(P/'BootResetCore.h').read_text();br=br[br.index('enum {'):br.index('struct br_found')]
prefix=r'''
#include <cstdint>
#include <cstdio>
#include <cassert>
#include <map>
#include <vector>
#include <memory>
#include <cstring>
using IOOptionBits=unsigned;using wait_result_t=int;using thread_t=void *;
static constexpr unsigned kIOMapInhibitCache=1,kIOMapAnywhere=2;static constexpr thread_t THREAD_NULL=nullptr;
static uint64_t clockNs=0;static unsigned terminations=0,powerCalls=0;static bool powerFail=false,clockFail=false,wrongEndpoint=false,linkFail=false;
static std::vector<uint64_t> mapped;static std::map<uint64_t,std::unique_ptr<uint32_t[]>> windows;
static std::map<unsigned,uint8_t> pmic;
struct IOMemoryMap{uint64_t pa;uintptr_t getVirtualAddress(){return reinterpret_cast<uintptr_t>(windows[pa].get());}void release(){}};
struct IODeviceMemory {
 uint64_t pa,bytes;
 static IODeviceMemory *withRange(uint64_t p,uint64_t n){
  static const uint64_t allowed[]={0x100000,0xf100000,0x1c00000,0x60000000,0x1c06000,0x1fd5000,0x60001000,0x60100000,0xc400000,0xc42d000,0xc440000,0xc500000};
  bool found=false;for(auto a:allowed)found|=a==p;assert(found);mapped.push_back(p);
  if(!windows.count(p)){
   windows[p]=std::make_unique<uint32_t[]>((n+3)/4);auto r=windows[p].get();
   if(p==0x100000){r[0x6b004/4]=r[0x6c000/4]=1u<<31;}
   if(p==0x60000000){r[0x728/4]=linkFail?0:0x11;r[0x72c/4]=linkFail?0:16;r[4/4]=4;}
   if(p==0x60100000)r[0]=wrongEndpoint?0xffffffff:0x110717cb;
   if(p==0xc400000){r[0]=0x70000000;r[4/4]=1;r[0x2000/4]=0x0ba<<8;}
  }
  return new IODeviceMemory{p,n};
 }
 IOMemoryMap *map(unsigned){return new IOMemoryMap{pa};}void release(){delete this;}
};
static void IODelay(unsigned us){clockNs+=uint64_t(us)*1000;if(!clockFail && windows.count(0x100000)){auto g=windows[0x100000].get();g[0x6b074/4]&=~1u;g[0x6b058/4]&=~1u;}}
static void IOSleep(unsigned ms){IODelay(ms*1000);}
static uint64_t mach_absolute_time(){return clockNs;}static void absolutetime_to_nanoseconds(uint64_t n,uint64_t *p){*p=n;}
static thread_t current_thread(){return nullptr;}static void thread_set_thread_name(thread_t,const char *){}static void thread_terminate(thread_t){++terminations;}
static int kernel_thread_start(void (*)(void *,int),void *,thread_t *t){*t=(void*)1;return 0;}static void thread_deallocate(thread_t){}
static bool PE_parse_boot_argn(const char *,unsigned *,unsigned){return false;}
static void kprintf(const char *,...){}
'''+br+r'''
static int br_read8(volatile uint32_t *,const br_arbiter *,int a,uint8_t r,uint8_t *p){assert(a==0);*p=pmic[r];return 0;}
static int br_write8(volatile uint32_t *,int a,uint8_t r,uint8_t v){assert(a==0);pmic[r]=v;return 0;}
extern "C" int gts_wifi_power176(void){++powerCalls;auto t=windows[0xf100000].get();assert(!(t[(80*0x1000+4)/4]&2) && !(t[(94*0x1000+4)/4]&2));return powerFail?-1:0;}
'''
# MMIO ordering in the actual source uses ARM barriers, replaced by a host
# compiler barrier in this fixture; register algorithms are unchanged.
probe=probe.replace('__asm__ volatile("dsb sy" ::: "memory");','__asm__ volatile("" ::: "memory");')
tail=r'''
static void reset(){mapped.clear();windows.clear();pmic={{4,0},{5,0x11},{0x40,1},{0x44,2},{0x46,0x80}};memset((void*)native_wifi_stats,0,sizeof(native_wifi_stats));memset((void*)native_wifi_pmic,0,sizeof(native_wifi_pmic));gPmic={};clockNs=0;powerCalls=0;powerFail=clockFail=wrongEndpoint=linkFail=false;}
int main(){unsigned cases=0;
reset();wifiThread(nullptr,0);assert(native_wifi_stats[0]==17 && native_wifi_stats[15]==0x110717cb && powerCalls==1);assert(!(windows[0x60000000][1]&4));assert(windows[0xf100000][80*0x1000/4]==(3u|7u<<6|1u<<9));assert(mapped.back()==0x60100000);++cases;
reset();powerFail=true;wifiThread(nullptr,0);assert(int32_t(native_wifi_stats[0])==-9 && !windows.count(0x60000000));assert(!(windows[0xf100000][(80*0x1000+4)/4]&2));++cases;
reset();clockFail=true;wifiThread(nullptr,0);assert(int32_t(native_wifi_stats[0])==-12 && !windows.count(0x60000000));++cases;
reset();linkFail=true;wifiThread(nullptr,0);assert(int32_t(native_wifi_stats[0])==-16 && !windows.count(0x60100000));assert(clockNs<25000000000ull);++cases;
reset();wrongEndpoint=true;wifiThread(nullptr,0);assert(int32_t(native_wifi_stats[0])==-18 && !(windows[0xf100000][(94*0x1000+4)/4]&2));++cases;
printf("PASS176 %u exact PCIe flow cases: Samsung pin setup, cold-reset-before-power, WCN7850 ID, no bus mastering, power/clock/link/identity failures bounded\n",cases);
}
'''
p=R/'tests/wifi-pcie176.cpp';p.write_text(prefix+probe+tail)
subprocess.run(['clang++','-std=c++17','-Wall','-Wextra','-Werror','-Wno-unused-function','-Wno-unused-const-variable','-fsanitize=address,undefined','-I'+str(P),p,'-o','/tmp/wifi-pcie176'],check=True)
out=subprocess.check_output(['/tmp/wifi-pcie176'],text=True,env={**__import__('os').environ,'ASAN_OPTIONS':'detect_leaks=0'});print(out)
(R/'tests/wifi-pcie176.json').write_text(json.dumps(dict(passed=True,hardware=False,result=out,source_sha256=hashlib.sha256((P/'WifiProbe.cpp').read_bytes()).hexdigest()),indent=2))
