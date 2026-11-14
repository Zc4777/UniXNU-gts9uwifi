from pathlib import Path
import shutil

workspace = Path(__file__).resolve().parents[1]
previous = workspace / 'work/gpu197'
out = workspace / 'work/gpu198'
board = Path.home() / 'unixnu-work/UniXNU-gts9uwifi'
for name in ('kernel', 'metadata', 'sources'):
    (out / name).mkdir(parents=True, exist_ok=True)
for name in ('payload.img', 'unixnu.toml', 'kernel.macho.gpuaddon', 'kernel.macho.trustcache',
             'kernel.macho.adt', 'checks.json', 'reload-layout.json'):
    shutil.copyfile(previous / 'metadata' / name, out / 'metadata' / name)
shutil.copyfile(previous / 'firmware.json', out / 'firmware.json')
policy = board / 'package/GtsDesktopPolicy144.h'
baseline = out / 'sources/GtsDesktopPolicy144.before198.h'
if not baseline.exists():
    shutil.copyfile(policy, baseline)
before = baseline.read_text()
needle = 'static constexpr uint64_t GtsDesktopVa144=2ull*1024*1024*1024,GtsDesktopBo144=64ull*1024*1024;'
assert before.count(needle) == 1
after = before.replace(needle, '''static constexpr uint64_t GtsDesktopVa144=2ull*1024*1024*1024;
// Match the scoped native client's advertised max_bo_bytes. New Metal requests
// 80MiB BOs; the former 64MiB board filter rejected them before core allocation.
// The native VM and allocator still validate alignment, range and memory limits.
static constexpr uint64_t GtsDesktopBo144=GtsDesktopVa144;''')
policy.write_text(after)
(out / 'sources/GtsDesktopPolicy144.h').write_text(after)
for name in ('build', 'compact', 'pack', 'pack-audio'):
    source = (workspace / f'work/{name}197.py').read_text().replace('197', '198')
    (workspace / f'work/{name}198.py').write_text(source)
print('Staged198 board BO limit matches native scoped 2GiB max; v197 authenticated recovery and payload preserved', flush=True)
