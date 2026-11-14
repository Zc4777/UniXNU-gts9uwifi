"""Fix v200's GMU busy-counter mask and preserve it through GPU recovery."""
from pathlib import Path
import json
import shutil

workspace = Path(__file__).resolve().parents[1]
prior = workspace / 'work/gpu200'
out = workspace / 'work/gpu201'
board = Path.home() / 'unixnu-work/UniXNU-gts9uwifi'
out.mkdir(exist_ok=True)
for directory in ('kernel', 'metadata', 'sources', 'before201'):
    (out / directory).mkdir(exist_ok=True)
for name in ('payload.img', 'unixnu.toml', 'kernel.macho.gpuaddon', 'kernel.macho.trustcache',
             'kernel.macho.adt', 'checks.json', 'reload-layout.json'):
    shutil.copyfile(prior / 'metadata' / name, out / 'metadata' / name)
shutil.copyfile(prior / 'firmware.json', out / 'firmware.json')

def baseline(name):
    copy = out / 'before201' / name
    source = board / 'package' / name
    if not copy.exists():
        shutil.copyfile(source, copy)
    return copy.read_text()

text = baseline('GtsGmuGx84.cpp')
helper = '''
// GPU_CX_BUSY_MASK excludes the set bits; this differs from the RBBM GPU
// busy selector. Masking all 32 bits makes the XO power counter count no work.
bool configureBusy201(ShengGmuDevice *device)
{
    if(!device)return false;
    auto &io=device->io;uint32_t selector=0;
    return !io.read32(io.cookie,ShengGmuCore,CounterSelect,&selector) &&
        !io.write32(io.cookie,ShengGmuCore,BusyMask,0xff000000u) &&
        !io.write32(io.cookie,ShengGmuCore,CounterSelect,(selector&~0xffu)|(1u<<5)) &&
        !io.write32(io.cookie,ShengGmuCore,CounterControl,1) && !io.barrier(io.cookie);
}
'''
needle = 'bool readBusy(ShengGmuIo &io, uint64_t &ticks)'
assert text.count(needle) == 1
text = text.replace(needle, helper + '\n' + needle)
text = text.replace('    uint32_t selector = 0;\n', '')
needle = '''        io.read32(io.cookie, ShengGmuCore, CounterSelect, &selector) ||
        io.write32(io.cookie, ShengGmuCore, BusyMask, 0xffffffffu) ||
        io.write32(io.cookie, ShengGmuCore, CounterSelect, (selector & ~0xffu) | (1u << 5)) ||
        io.write32(io.cookie, ShengGmuCore, CounterControl, 1) ||
        io.barrier(io.cookie) || !readBusy(io, previousBusy) ||'''
assert text.count(needle) == 1
text = text.replace(needle, '        !configureBusy201(device) || !readBusy(io, previousBusy) ||')
needle = '            native_gpu_dcvs[4]=uint32_t(windowBusy*100/windowUs);'
assert text.count(needle) == 1
text = text.replace(needle, needle + '''
            uint32_t mask=0,select=0,control=0;
            io.read32(io.cookie,ShengGmuCore,BusyMask,&mask);
            io.read32(io.cookie,ShengGmuCore,CounterSelect,&select);
            io.read32(io.cookie,ShengGmuCore,CounterControl,&control);
            kprintf("GTSDCVS201 sample level=%u mhz=%u busy-pct=%u busy-us=%llu window-us=%llu ticks=%llu mask=%x select=%x control=%x\\n",
                current,GtsGpuDcvs::MHz[current],native_gpu_dcvs[4],
                (unsigned long long)windowBusy,(unsigned long long)windowUs,
                (unsigned long long)ticks,mask,select,control);''')
needle = 'extern "C" void gts_gpu_dcvs_start164(void)'
assert text.count(needle) == 1
text = text.replace(needle, '''extern "C" bool gts_gpu_dcvs_rearm201(ShengGmuDevice *device)
{
    const bool ready=configureBusy201(device);
    kprintf("GTSDCVS201 counter-ready=%u mask=ff000000\\n",unsigned(ready));
    return ready;
}

''' + needle)
(board / 'package/GtsGmuGx84.cpp').write_text(text)
(out / 'sources/GtsGmuGx84.cpp').write_text(text)

text = baseline('GtsGpuRuntime200.cpp')
text = text.replace('extern "C" void native_adreno_gpu_interrupt(uint32_t);',
    'extern "C" void native_adreno_gpu_interrupt(uint32_t);\nextern "C" bool gts_gpu_dcvs_rearm201(ShengGmuDevice *);')
needle = '    gpuHwInit();\n'
assert text.count(needle) == 1
text = text.replace(needle, needle + '    if(!gts_gpu_dcvs_rearm201(device200))return fail(8,kIOReturnIOError);\n')
(board / 'package/GtsGpuRuntime200.cpp').write_text(text)
(out / 'sources/GtsGpuRuntime200.cpp').write_text(text)

# Keep the entire upstream recovery policy. Emit evidence around an actual
# recovery instead of conflating it with normal early boot initialization.
path = board / 'scripts/gts-runtime200.py'
copy = out / 'before201/gts-runtime200.py'
if not copy.exists():
    shutil.copyfile(path, copy)
text = copy.read_text()
needle = '    return text\n'
start = text.index('def publish200(text):')
assert text[start:].count(needle) == 1
additional = '''    text = replace(text, '                NativeAdrenoRecovery result{};',
        '                kprintf("GTSREC201 begin fault=%x far=%x/%x syndrome=%x dead=%u outstanding=%lu\\\\n",fault[0],fault[1],fault[2],fault[3],g.submit->deadReason(),(unsigned long)g.submit->outstanding());\\n                NativeAdrenoRecovery result{};')
    point = '                native_adreno_recovery[3]=result.fence;'
    text = replace(text, point,
        '                kprintf("GTSREC201 done fence=%u status=%x guilty=%u replayed=%u stranded=%u info=%x/%x/%x/%x\\\\n",result.fence,uint32_t(status?status:result.status),unsigned(result.guilty!=nullptr),result.replayed,unsigned(g.submit->lastRecoveryStranded()),g.submit->recoveryInfo(0),g.submit->recoveryInfo(1),g.submit->recoveryInfo(2),g.submit->recoveryInfo(3));\\n' + point)
'''
text = text[:start] + text[start:].replace(needle, additional + needle)
path.write_text(text)
shutil.copyfile(path, out / 'sources/gts-runtime200.py')

# Reuse all current upstream module overrides and the identical signed GPU
# payload. Only the native kernel changes, so no new userspace vnode is needed.
for name in ('build', 'compact', 'pack', 'pack-audio'):
    text = (workspace / f'work/{name}200.py').read_text()
    for old, new in [('gpu200', 'gpu201'), ('kernel200', 'kernel201'),
                     ('metadata200', 'metadata201'), ('baseline200', 'baseline201'),
                     ('make_payload200', 'make_payload201'), ('reload_layout200', 'reload_layout201'),
                     ('pack-audio200.py', 'pack-audio201.py'), ('PUBLISHED200', 'PUBLISHED201'),
                     ('v200', 'v201')]:
        text = text.replace(old, new)
    (workspace / f'work/{name}201.py').write_text(text)
(out / 'change.json').write_text(json.dumps(dict(parent=200,userspace_changed=False,
    busy_mask_before='ffffffff',busy_mask_after='ff000000',
    counter_rearmed_after_reset=True,hardware_tested=False,
    source='https://raw.githubusercontent.com/torvalds/linux/master/drivers/gpu/drm/msm/adreno/a6xx_gpu.c'),indent=2))
print('Staged201 GMU mask ff000000, reset counter rearm, periodic load and recovery evidence; unchanged userspace', flush=True)
