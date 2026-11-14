from pathlib import Path
import subprocess,json,hashlib,re,os
C=Path(__file__).resolve().parents[1];R=C/'work/wifi-gpu177';P=Path.home()/'unixnu-work/UniXNU-gts9uwifi/package';U=P.parents[1]/'UniXNU';B=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-11/f-tab-s9-ultra-wifi')
def run(args):
 p=subprocess.run(list(map(str,args)),capture_output=True,text=True,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'});assert p.returncode==0,p.stdout+p.stderr;return p.stdout
# Full existing startup oracle, now also exercise the isolated source decoder.
s=(B/'work/test-startup74.cpp').read_text().replace('#include "GtsGmuPreflight74.h"','#include "GtsGmuPreflight74.h"\n#include "GtsGpuFirmware86.h"\n#include "GtsGmuFirmware74.h"')
s=s.replace('int main(){',r'''int main(){
 std::vector<uint8_t> owned(GtsGmuBytes177);GtsGpuFirmwareResult86 decoded={};
 CHECK(gtsGpuDecode86(gtsGmuHex177,sizeof(gtsGmuHex177)-1,GtsGmuBytes177,gtsGmuDigest177,owned.data(),owned.size(),&decoded)==0);
 CHECK(decoded.verified==1 && decoded.decoded==66844 && !memcmp(owned.data(),gtsGmuFirmware74,owned.size()));
 std::vector<char> encoded(gtsGmuHex177,gtsGmuHex177+sizeof(gtsGmuHex177)-1);
 for(size_t off:{size_t(0),size_t(12000),encoded.size()-1}){
  char old=encoded[off];encoded[off]='X';CHECK(gtsGpuDecode86(encoded.data(),encoded.size(),owned.size(),gtsGmuDigest177,owned.data(),owned.size(),&decoded)==2);CHECK(!decoded.verified && decoded.bad_character==(off&~size_t(1)));encoded[off]=old;
  encoded[off]=old=='0'?'1':'0';CHECK(gtsGpuDecode86(encoded.data(),encoded.size(),owned.size(),gtsGmuDigest177,owned.data(),owned.size(),&decoded)==3);CHECK(!decoded.verified);encoded[off]=old;
 }
 CHECK(gtsGpuDecode86(encoded.data(),encoded.size()-1,owned.size(),gtsGmuDigest177,owned.data(),owned.size(),&decoded)==1 && !decoded.verified);
 CHECK(gtsGpuDecode86(encoded.data(),encoded.size(),owned.size(),gtsGmuDigest177,owned.data(),owned.size()-1,&decoded)==1 && !decoded.verified);
 puts("PASS177 isolated GMU decode: exact image, 3 invalid-hex positions, 3 valid-hex mutations, truncated source and short allocation rejected");
''')
test=R/'tests/gmu177.cpp';test.write_text(s);F=U/'kits/AdrenoFirmware';A=U/'drivers/Adreno740';T=R/'tests';(T/'ShengGmuVotesSource.h').write_bytes((P/'GtsGmuVotes74Source.h').read_bytes())
flags=['-O1','-ffunction-sections','-fdata-sections','-fsanitize=address,undefined','-Wall','-Wextra','-Werror','-Wno-unused-const-variable','-I'+str(T),'-I'+str(P),'-I'+str(F),'-I'+str(A)];objects=[]
for src in [F/'AdrenoFirmware.c',F/'AdrenoHfiVotes.c',F/'AdrenoHfiStartup.c',P/'ShengGmuVotes.c',A/'NativeAdrenoSha256.cpp',test]:
 obj=T/(src.stem+'.o');run(['clang' if src.suffix=='.c' else 'clang++',*flags,'-std=c11' if src.suffix=='.c' else '-std=c++17','-c',src,'-o',obj]);objects.append(obj)
run(['clang++','-fsanitize=address,undefined','-Wl,--gc-sections',*objects,'-o',T/'gmu177']);out=run([T/'gmu177']);(T/'gmu177.log').write_text(out)
(T/'gmu177.json').write_text(json.dumps(dict(passed=True,hardware=False,decoded_bytes=66844,new_decoder_negative_cases=8,existing_preflight_controls=24,truncated_parser_extents=66844,block_count=15,source_sha256={n:hashlib.sha256((P/n).read_bytes()).hexdigest() for n in ['GtsGmuStartup74.cpp','GtsGmuPreflight74.h','GtsGmuFirmware177.h']}),indent=2));print(out.splitlines()[0],out.splitlines()[-1],sep='\n',flush=True)
# Adapt exact board flow fixture: emulate BAR mask readback at a real MMIO
# barrier, exercise original PCIe flow and assert SMMU registers remain equal.
s=(C/'work/test_wifi_pcie176.py').read_text();prefix=s.split("prefix=r'''",1)[1].split("'''+br+r'''",1)[0]
br=(P/'BootResetCore.h').read_text();br=br[br.index('enum {'):br.index('struct br_found')];stub=s.split("'''+br+r'''",1)[1].split("'''",1)[0]
prefix=prefix.replace('0xc500000};','0xc500000,0x15000000,0x60400000};').replace('static bool powerFail=false','static bool invalidBar=false;static bool powerFail=false')
prefix=prefix.replace('if(p==0xc400000)',r'''if(p==0x15000000){r[0]=0x290406;r[0x20/4]=0x4c017e69;r[0x24/4]=0x60000046;r[0x28/4]=0x5111;for(unsigned i=0;i<105;++i)r[(0xc00+4*i)/4]=0x20000;}
   if(p==0x60400000){r[2]=0x1000000;r[0x28/4]=0x100;r[0x2c/4]=0x200;r[0x128/4]=1;}
   if(p==0xc400000)''')
prefix+=r'''
static void fixtureBarrier(){if(windows.count(0x60100000) && windows[0x60100000][4]==0xffffffffu)windows[0x60100000][4]=invalidBar?0xffffffffu:0xffe00004u;}
'''
probe=(P/'WifiProbe.cpp').read_text();probe='\n'.join(l for l in probe.splitlines() if not l.startswith('#include <') and l!='#include "BootResetCore.h"');probe=re.sub(r'__asm__ volatile\("dsb sy"\s*:::\s*"memory"\);','fixtureBarrier();',probe)
tail=s.split("tail=r'''",1)[1].split("'''",1)[0];tail=tail.replace('powerFail=clockFail=wrongEndpoint=linkFail=false','invalidBar=powerFail=clockFail=wrongEndpoint=linkFail=false').replace('native_wifi_stats[0]==17','native_wifi_stats[0]==18').replace('assert(mapped.back()==0x60100000);','assert(mapped.back()==0x60400000);assert((windows[0x60100000][1]&6)==2);for(unsigned i=0;i<105;++i){assert(windows[0x15000000][(0xc00+4*i)/4]==0x20000);assert(windows[0x15000000][(0x800+4*i)/4]==0);}assert(windows[0x15000000][0]==0x290406);')
tail=tail.replace('printf("PASS176',r'''reset();invalidBar=true;wifiThread(nullptr,0);assert(native_wifi_stats[0]==17 && !windows.count(0x60400000) && !(windows[0x60100000][1]&6));++cases;
GtsWifiBar177 b={};for(unsigned n=12;n<=21;++n){unsigned mask=(~((1u<<n)-1))|4;assert(gtsWifiBar177(mask,&b) && b.size==(1u<<n) && !(b.address&(b.size-1)));++cases;}
for(unsigned mask:{0u,1u,0xffffffffu,0xfff00002u,0xfff00006u,0xfffff804u,0xffc00004u}){assert(!gtsWifiBar177(mask,&b));++cases;}
assert(gtsWifiSid177(0x80001401,0x1401));assert(gtsWifiSid177(0x80011400,0x1401));assert(!gtsWifiSid177(0x00001401,0x1401));assert(!gtsWifiSid177(0x80001400,0x1401));cases+=4;
printf("PASS177''')
test=T/'wifi-pcie177.cpp';test.write_text(prefix+br+stub+probe+tail);run(['clang++','-std=c++17','-Wall','-Wextra','-Werror','-Wno-unused-function','-Wno-unused-const-variable','-fsanitize=address,undefined','-I'+str(P),test,'-o',T/'wifi-pcie177']);out=run([T/'wifi-pcie177']);print(out,flush=True)
(T/'wifi-pcie177.json').write_text(json.dumps(dict(passed=True,hardware=False,result=out,source_sha256={n:hashlib.sha256((P/n).read_bytes()).hexdigest() for n in ['WifiProbe.cpp','GtsWifiPreflight177.h']},SMMU_writes=0,endpoint_bus_master=False),indent=2))
