from pathlib import Path
import subprocess,json,os,hashlib
C=Path(__file__).resolve().parents[1];R=C/'work/wifi178';P=Path.home()/'unixnu-work/UniXNU-gts9uwifi/package';T=R/'tests';A=P.parents[1]/'UniXNU/drivers/Adreno740'
def run(args):
 p=subprocess.run(list(map(str,args)),capture_output=True,text=True,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'});assert p.returncode==0,p.stdout+p.stderr;return p.stdout
source=(P/'GtsWifiFirmware178.cpp').read_text();source='\n'.join(l for l in source.splitlines() if not l.startswith('#include <'))
source=source.replace('memcpy(owned[i],f.begin,f.bytes);','memcpy(owned[i],f.begin,f.bytes);if(int(i)==fixtureCorrupt)owned[i][f.bytes/2]^=1;')
prefix=r'''
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cassert>
static int fixtureFail=-1,fixtureCorrupt=-1,allocations;
static void *IOMallocData(size_t n){return allocations++==fixtureFail?nullptr:malloc(n);}
static void kprintf(const char *,...){}
'''
tail=r'''
static void reset(){for(auto &p:owned){free(p);p=nullptr;}attempted=ready=false;fixtureFail=fixtureCorrupt=-1;allocations=0;}
int main(){unsigned cases=0;const uint8_t *data=nullptr;size_t bytes=0;
assert(gts_wifi_firmware_get178("amss.bin",&data,&bytes)==-1);++cases;
assert(!gts_wifi_firmware_prepare178() && ready && allocations==4);for(unsigned i=0;i<4;++i){auto &f=gtsWifiFirmware178[i];assert(!gts_wifi_firmware_get178(f.name,&data,&bytes) && bytes==f.bytes && data==owned[i] && data!=f.begin && !memcmp(data,f.begin,bytes));}++cases;
assert(!gts_wifi_firmware_get178("ath12k/WCN7850/hw2.0/amss.bin",&data,&bytes));assert(gts_wifi_firmware_get178("unknown.bin",&data,&bytes)==-1);assert(gts_wifi_firmware_get178(nullptr,&data,&bytes)==-1);assert(gts_wifi_firmware_get178("m3.bin",nullptr,&bytes)==-1);assert(gts_wifi_firmware_get178("m3.bin",&data,nullptr)==-1);++cases;
assert(!gts_wifi_firmware_prepare178() && allocations==4);++cases;
for(unsigned i=0;i<4;++i){reset();fixtureFail=i;assert(gts_wifi_firmware_prepare178()==-3 && !ready);assert(gts_wifi_firmware_get178("amss.bin",&data,&bytes)==-1);int before=allocations;assert(gts_wifi_firmware_prepare178()==-1 && allocations==before);++cases;}
for(unsigned i=0;i<4;++i){reset();fixtureCorrupt=i;assert(gts_wifi_firmware_prepare178()==-4 && !ready);assert(gts_wifi_firmware_get178("amss.bin",&data,&bytes)==-1);int before=allocations;assert(gts_wifi_firmware_prepare178()==-1 && allocations==before);++cases;}
assert(cases==12);reset();puts("PASS178 12 actual firmware-loader cases: 4 complete owned hashes, allocation/corruption rejection, no retry or unvalidated publication");
}
'''
test=T/'firmware178.cpp';test.write_text(prefix+source+tail)
asm=(P/'GtsWifiFirmware178.S').read_text().replace('.section __DATA,__wlan_fw178,regular','.section .rodata').replace('_gts_wifi_fw_','gts_wifi_fw_')+'\n.section .note.GNU-stack,"",@progbits\n';(T/'firmware178.S').write_text(asm)
run(['clang','-c',T/'firmware178.S','-o',T/'firmware178.data.o','-Wa,-I'+str(P)])
run(['clang++','-std=c++17','-O1','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-I'+str(P),'-I'+str(A),test,A/'NativeAdrenoSha256.cpp',T/'firmware178.data.o','-o',T/'firmware178'])
out=run([T/'firmware178']);print(out,flush=True)
(T/'firmware178.json').write_text(json.dumps(dict(passed=True,hardware=False,result=out,source_sha256=hashlib.sha256((P/'GtsWifiFirmware178.cpp').read_bytes()).hexdigest(),manifest=json.loads((R/'firmware/manifest.json').read_text())),indent=2))
