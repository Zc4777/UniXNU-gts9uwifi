from pathlib import Path

workspace = Path(__file__).resolve().parents[1]
out = workspace / 'work/gpu200'
board = Path.home() / 'unixnu-work/UniXNU-gts9uwifi'
path = board / 'package/GtsGmuGx84.cpp'
text = (out / 'before200/board/package/GtsGmuGx84.cpp').read_text()
text = text.replace('static uint32_t touchReports;', '''static uint32_t touchReports;
// Upstream submission traces read the current, successfully applied GPU level.
// Preserve the upstream status layout; the existing Samsung HFI owner votes.
extern "C" {volatile uint32_t native_gpu_dcvs[15];}''')
text = text.replace('    unsigned transitions = 0;', '''    unsigned transitions = 0;
    uint64_t windowUs=0,windowBusy=0,levelUs[8]={};''')
text = text.replace('BusyMask, 0xff000000u', 'BusyMask, 0xffffffffu')
text = text.replace('    policy.lastWorkUs = previousUs;', '''    native_gpu_dcvs[0]=1;native_gpu_dcvs[1]=current;
    policy.lastWorkUs = previousUs;''')
text = text.replace('''        if (nowUs < previousUs || ticks < previousBusy)
            break;''', '''        if (nowUs < previousUs)
            break;
        // A successful upstream GPU reset reinitializes its counters. Rebase
        // this measurement instead of leaving the GPU at its pre-hang level.
        if(ticks<previousBusy){previousBusy=ticks;previousUs=nowUs;continue;}''')
text = text.replace('        const uint32_t nextTouches =', '''        windowUs+=elapsed;windowBusy+=busyUs;
        if(current>=1 && current<=8)levelUs[current-1]+=elapsed;
        if(windowUs>=10000000){
            native_gpu_dcvs[4]=uint32_t(windowBusy*100/windowUs);
            for(unsigned i=0;i<8;++i){native_gpu_dcvs[5+i]=uint32_t(levelUs[i]*100/windowUs);levelUs[i]=0;}
            windowUs=windowBusy=0;
        }
        const uint32_t nextTouches =''')
text = text.replace('''        if (!vote(device, next.level, bandwidth))
            break;''', '''        if (!vote(device, next.level, bandwidth)) {
            native_gpu_dcvs[3]=native_gpu_dcvs[3]+1;
            break;
        }''')
text = text.replace('        current = next.level;', '''        current = next.level;
        native_gpu_dcvs[1]=current;native_gpu_dcvs[2]=native_gpu_dcvs[2]+1;
        if(unsigned(next.reason)==5)native_gpu_dcvs[13]=native_gpu_dcvs[13]+1;
        if(unsigned(next.reason)==6)native_gpu_dcvs[14]=native_gpu_dcvs[14]+1;''')
text = text.replace('stopped:\n', 'stopped:\n    native_gpu_dcvs[0]=0;\n')
text = text.replace('  dcvsInitialLevel = point.perf;', '  dcvsInitialLevel = point.perf;native_gpu_dcvs[1]=point.perf;')
path.write_text(text)
(out / 'sources/GtsGmuGx84.cpp').write_text(text)
print('DCVS200 exports actual applied GPU level; full busy mask and reset-counter rebasing', flush=True)
