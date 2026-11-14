"""Bounded cache batching for fragmented imports; expose upstream phase timers."""
from pathlib import Path
import json
import shutil

workspace = Path(__file__).resolve().parents[1]
prior = workspace / 'work/gpu202'
out = workspace / 'work/gpu203'
root = Path.home() / 'unixnu-work'
board = root / 'UniXNU-gts9uwifi'
gpu = root / 'tools/gts-upstream200/Adreno740'
out.mkdir(exist_ok=True)
for directory in ('kernel', 'metadata', 'sources', 'before203'):
    (out / directory).mkdir(exist_ok=True)
for name in ('payload.img', 'unixnu.toml', 'kernel.macho.gpuaddon', 'kernel.macho.trustcache',
             'kernel.macho.adt', 'checks.json', 'reload-layout.json'):
    shutil.copyfile(prior / 'metadata' / name, out / 'metadata' / name)
shutil.copyfile(prior / 'firmware.json', out / 'firmware.json')

def baseline(path):
    copy = out / 'before203' / path.name
    if not copy.exists():
        shutil.copyfile(path, copy)
    return copy.read_text()

path = gpu / 'NativeAdrenoCpu.cpp'
text = baseline(path)
needle = '/* A user BO\'s pages become Normal non-cacheable'
assert text.count(needle) == 1
text = text.replace(needle, (workspace / 'work/GtsCacheBatch203.inc').read_text() + '\n' + needle)
path.write_text(text)
(out / 'sources' / path.name).write_text(text)

path = gpu / 'NativeAdrenoMemory.cpp'
text = baseline(path)
start = text.index('IOReturn NativeAdrenoMemory::maintainImported(')
end = text.index('\n}', start) + 2
text = text[:start] + '''IOReturn gtsMaintainPhysicalSpans203(const NativeAdrenoPhysicalSpan *,size_t,size_t,size_t,NativeAdrenoCacheOperation);
IOReturn NativeAdrenoMemory::maintainImported(size_t offset,size_t bytes,NativeAdrenoCacheOperation op)
{
    return gtsMaintainPhysicalSpans203(spans_,span_count_,offset,bytes,op);
}''' + text[end:]
path.write_text(text)
(out / 'sources' / path.name).write_text(text)

path = board / 'package/GtsGmuGx84.cpp'
text = baseline(path)
needle = 'static uint32_t touchReports;'
assert text.count(needle) == 1
text = text.replace(needle, needle + '''
extern "C" {
extern volatile uint64_t native_adreno_submit_us[8];
extern volatile uint64_t native_adreno_cache_stats[5],native_adreno_reassert_ticks;
extern volatile uint32_t native_adreno_bo_memory[8],native_adreno_import_memory[4];
}
static void gpuPhases203()
{
    static uint64_t last[8],cacheTicks,cacheBytes,reassertTicks;
    uint64_t current[8],delta[8];
    for(unsigned i=0;i<8;++i){current[i]=native_adreno_submit_us[i];delta[i]=current[i]-last[i];last[i]=current[i];}
    const uint64_t ticks=native_adreno_cache_stats[0],bytes=native_adreno_cache_stats[1],reassert=native_adreno_reassert_ticks;
    uint64_t cacheNs=0,reassertNs=0;
    absolutetime_to_nanoseconds(ticks-cacheTicks,&cacheNs);
    absolutetime_to_nanoseconds(reassert-reassertTicks,&reassertNs);
    const uint64_t count=delta[0];
    kprintf("GTSGPU203 window submits=%llu cpu-us=%llu validate=%llu reassert=%llu publish=%llu log=%llu ring=%llu cache-us=%llu cache-MiB=%llu page-attr-us=%llu owned-MiB=%u import-KiB=%u\\n",
        (unsigned long long)count,(unsigned long long)(count?delta[6]/count:0),
        (unsigned long long)(count?delta[1]/count:0),(unsigned long long)(count?delta[2]/count:0),
        (unsigned long long)(count?delta[3]/count:0),(unsigned long long)(count?delta[4]/count:0),
        (unsigned long long)(count?delta[5]/count:0),(unsigned long long)(cacheNs/1000),
        (unsigned long long)((bytes-cacheBytes)>>20),(unsigned long long)(reassertNs/1000),
        native_adreno_bo_memory[4],native_adreno_import_memory[1]);
    cacheTicks=ticks;cacheBytes=bytes;reassertTicks=reassert;
}''')
needle = '            windowUs=windowBusy=0;'
assert text.count(needle) == 1
text = text.replace(needle, '            gpuPhases203();\n' + needle)
path.write_text(text)
(out / 'sources' / path.name).write_text(text)

# Export existing stall snapshots only when a real recovery is about to reset
# the hardware. There is no extra per-frame capture and no altered fault policy.
path = board / 'package/GtsGpuRuntime200.cpp'
text = baseline(path)
needle = 'namespace {\n'
assert text.count(needle) == 1
text = text.replace(needle, '''extern "C" {
extern volatile uint32_t native_adreno_stall[2+NativeAdrenoRingStallWords];
extern volatile uint32_t native_adreno_stall_mem[59],native_adreno_stall_ring[10];
extern volatile uint32_t native_adreno_stall_hang;
}
''' + needle)
needle = '    ioError200=0;\n'
assert text.count(needle) == 1
text = text.replace(needle, needle + '''    if(native_gpu_restart[0]) {
        kprintf("GTSSTALL203 hang=%u fence=%u waited=%u wait-ring=%u loaded=%u switch=%u pending=%u/%u age-us=%u/%u maps=%u/%u/%u/%u\\n",
            native_adreno_stall_hang,native_adreno_stall[0],native_adreno_stall_ring[1],
            native_adreno_stall_ring[2],native_adreno_stall_ring[3],native_adreno_stall_ring[4],
            native_adreno_stall_ring[5],native_adreno_stall_ring[6],native_adreno_stall_ring[8],native_adreno_stall_ring[9],
            native_adreno_stall_mem[55],native_adreno_stall_mem[56],native_adreno_stall_mem[57],native_adreno_stall_mem[58]);
        for(unsigned first=0;first<NativeAdrenoRingStallWords;first+=4) {
            uint32_t words[4]={};for(unsigned i=0;i<4 && first+i<NativeAdrenoRingStallWords;++i)words[i]=native_adreno_stall[2+first+i];
            kprintf("GTSCP203 first=%u words=%x/%x/%x/%x\\n",first,words[0],words[1],words[2],words[3]);
        }
    }
''')
path.write_text(text)
(out / 'sources' / path.name).write_text(text)

for name in ('build', 'compact', 'pack', 'pack-audio'):
    text = (workspace / f'work/{name}202.py').read_text()
    for old, new in [('gpu202', 'gpu203'), ('kernel202', 'kernel203'),
                     ('metadata202', 'metadata203'), ('baseline202', 'baseline203'),
                     ('make_payload202', 'make_payload203'), ('reload_layout202', 'reload_layout203'),
                     ('pack-audio202.py', 'pack-audio203.py'), ('PUBLISHED202', 'PUBLISHED203'),
                     ('v202', 'v203')]:
        text = text.replace(old, new)
    (workspace / f'work/{name}203.py').write_text(text)
(out / 'change.json').write_text(json.dumps(dict(parent=202,userspace_changed=False,
    cache_batch_max_pages=64,batch_across_scattered_spans=True,maintenance_ranges_unchanged=True,
    write_combine_reassertion_preserved=True,phase_timing_exported=True,hardware_tested=False),indent=2))
print('Staged203 cross-span cache barriers, native submit phase timers, recovery CP snapshots; no coherence shortcuts',flush=True)
