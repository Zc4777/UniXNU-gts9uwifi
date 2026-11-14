from pathlib import Path
import subprocess,json,hashlib
C=Path(__file__).resolve().parents[1];R=C/'work/audio-path-v173';D=Path.home()/'unixnu-work/UniXNU-gts9uwifi'
s=(D/'package/AudioProbe.cpp').read_text();body=s[s.index('void readAmpPath173('):s.index('\nbool powerUpAmps()')]
prefix=r'''#include <cstdint>
#include <cassert>
#include <cstring>
#include <string>
#include <cstdarg>
#include <cstdio>
#include "GtsCs35l45.h"
static struct {unsigned diagPathSamples173=0,diagRun173=1;struct {uintptr_t va;}pins[6];}gAudio;
static unsigned reads=0,delays=0;static bool failBus=false;static std::string logText;
static void kprintf(const char *fmt,...){char out[1024];va_list ap;va_start(ap,fmt);vsnprintf(out,sizeof out,fmt,ap);va_end(ap);logText+=out;}
static uint32_t rd32(uintptr_t,uint32_t r){return r?1:0xc4;}static void IODelay(unsigned){++delays;}
static bool runProgram(unsigned,const Cs35Step *steps,unsigned n,Cs35Run &run){
 assert(n<=4);for(unsigned i=0;i<n;++i){assert(steps[i].op==Cs35Read);++reads;run.reads[i]=steps[i].reg==0xe098?2:0;}return !failBus;}
'''
tail=r'''int main(){readAmpPath173("start");assert(reads==80 && delays==1024);assert(logText.find("pll-live=1 pll-history=0")!=std::string::npos);
unsigned before=reads;readAmpPath173("playing");assert(reads-before==16 && delays==2048);
failBus=true;readAmpPath173("failed-start");assert(logText.find("io=0")!=std::string::npos);failBus=false;
for(unsigned i=0;i<10;++i)readAmpPath173("playing");assert(gAudio.diagPathSamples173==8);before=reads;readAmpPath173("start");assert(reads==before && delays==8*1024);
puts("PASS173 exact production diagnostic function: read-only transactions, live/history split,16 playing reads, bounded8 samples, failure output");}
'''
p=R/'tests/audio-diag173.cpp';p.write_text(prefix+body+tail)
subprocess.run(['clang++','-std=c++17','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-I'+str(D/'package'),str(p),'-o','/tmp/audio-diag173'],check=True)
result=subprocess.check_output(['/tmp/audio-diag173'],text=True);print(result)
(R/'tests/audio-diag173-host.json').write_text(json.dumps(dict(passed=True,result=result,source_sha256=hashlib.sha256(s.encode()).hexdigest(),hardware=False),indent=2))
