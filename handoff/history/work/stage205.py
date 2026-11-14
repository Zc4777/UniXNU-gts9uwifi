"""Wire upstream idle shader priming into the Samsung Metal plugin."""
from pathlib import Path
import json
import shutil

workspace = Path(__file__).resolve().parents[1]
prior = workspace / 'work/gpu204'
out = workspace / 'work/gpu205'
root = Path.home() / 'unixnu-work'
board = root / 'UniXNU-gts9uwifi'
metal = root / 'tools/gts-upstream200/AdrenoMetal'
out.mkdir(exist_ok=True)
for directory in ('kernel', 'metadata', 'sources', 'before205', 'userspace'):
    (out / directory).mkdir(exist_ok=True)
for name in ('payload.img', 'unixnu.toml', 'kernel.macho.gpuaddon', 'kernel.macho.trustcache',
             'kernel.macho.adt', 'checks.json', 'reload-layout.json'):
    shutil.copyfile(prior / 'metadata' / name, out / 'metadata' / name)
shutil.copyfile(prior / 'firmware.json', out / 'firmware.json')

def baseline(path):
    copy = out / 'before205' / path.name
    if not copy.exists():
        shutil.copyfile(path, copy)
    return copy.read_text()

# Retain upstream library/function progress and build-key validation, and make
# the idle gate stricter for this board. Animation never forces a compile.
text = (metal / 'PrimeShaders.h').read_text()
assert text.count('static constexpr unsigned kQuietCommits = 8;') == 1
text = text.replace('static constexpr unsigned kQuietCommits = 8;', 'static constexpr unsigned kQuietCommits = 0;')
assert text.count('        if (now - began >= 10000) return now - began;') == 1
text = text.replace('        if (now - began >= 10000) return now - began;',
    '        // Samsung: ongoing UI work keeps priming paused; no forced compile after ten seconds.')
text = text.replace('imageUuid("/libvulkan_freedreno.dylib")', 'imageUuid("/libgts_turnip199.dylib")')
(board / 'package/PrimeShaders205.h').write_text(text)
(out / 'sources/PrimeShaders205.h').write_text(text)
list_path = out / 'sources/NativeAdrenoMetal.primelist'
list_path.write_text('/System/Library/Frameworks/QuartzCore.framework/default.metallib\n')

path = board / 'package/GtsDesktopPlugin144.mm'
text = baseline(path)
text = text.replace('#include "GtsPluginTrace147.h"', '#include "GtsPluginTrace147.h"\n#include "PrimeShaders205.h"')
needle = 'static void problem144(const char *problem){char text[224];snprintf(text,sizeof text,"Desktop144 problem %.190s",problem?problem:"<null>");line144(text);}'
assert text.count(needle) == 1
text = text.replace(needle, '''static void problem144(const char *problem){
 // Cache-only pipeline misses precede the real compile; keep a few examples
 // without spending the bounded serial text channel on every such query.
 static unsigned cacheMisses;
 if(problem && strstr(problem,"BinaryArchiveMiss") && __atomic_add_fetch(&cacheMisses,1,__ATOMIC_RELAXED)>4)return;
 char text[224];snprintf(text,sizeof text,"Desktop144 problem %.190s",problem?problem:"<null>");line144(text);
}
''' + (workspace / 'work/GtsWarm205.inc').read_text())
needle = 'while(client->serveOne(500)){'
assert text.count(needle) == 1
text = text.replace(needle, needle + 'if(stats.frames)__atomic_store_n(&firstFrame205,true,__ATOMIC_RELEASE);')
needle = '  if(!device144){line144("Desktop144 device-open failed");return nil;}'
assert text.count(needle) == 1
text = text.replace(needle, needle + '\n  startBackground205(cache,desktop);')
(out / 'sources/GtsDesktopPlugin144.mm').write_text(text)

path = board / 'package/GtsGpuUserGate113.h'
text = baseline(path)
assert text.count('if(lines<64)') == 1
text = text.replace('if(lines<64)', 'if(lines<1024)')
path.write_text(text)
(out / 'sources/GtsGpuUserGate113.h').write_text(text)

# Reuse the existing signed current Metal frontend/bridge and Turnip. Rebuild
# only the plugin, add its focused list as a Mach-O section, and replace its
# trust identity and versioned userdata bundle directory.
text = (workspace / 'work/userspace200.py').read_text()
text = text.replace("out = workspace / 'work/gpu200'", "out = workspace / 'work/gpu205'")
text = text.replace("prior = workspace / 'work/gpu199'", "prior = workspace / 'work/gpu204'")
start = text.index("source = (out / 'before200/board/package/GtsDesktopPlugin144.mm').read_text()")
end = text.index('source_path = board', start)
text = text[:start] + "source = (out / 'sources/GtsDesktopPlugin144.mm').read_text()\n" + text[end:]
needle = "'-Wl,-dead_strip', '-Wl,-no_adhoc_codesign', '-o', str(plugin)"
assert text.count(needle) == 1
text = text.replace(needle, "'-Wl,-dead_strip', '-Wl,-no_adhoc_codesign', '-Wl,-sectcreate,__DATA,__primelist,' + str(out / 'sources/NativeAdrenoMetal.primelist'), '-o', str(plugin)")
text = text.replace("info['CFBundleVersion'] = '200'", "info['CFBundleVersion'] = '205'")
text = text.replace("'addons199/NativeAdrenoMetal.bundle/', 'addons200/NativeAdrenoMetal.bundle/'",
                    "'addons200/NativeAdrenoMetal.bundle/', 'addons205/NativeAdrenoMetal.bundle/'")
text = text.replace("old = json.loads((prior / 'userspace-build.json').read_text())",
                    "old = json.loads((workspace / 'work/gpu200/userspace-build.json').read_text())")
text = text.replace("old['plugin']['cdhash']", "old['plugin_cdhash']")
text = text.replace("out / 'before200/board/package/GtsUserdataGpu169.h'", "out / 'before205/GtsUserdataGpu169.h'")
text = text.replace('before200.c', 'before205.c')
text = text.replace('extensions144[] = "/private/var/ngpu/addons199",', 'extensions144[] = "/private/var/ngpu/addons200",')
text = text.replace("after = before.replace(needle, 'extensions144[] = \"/private/var/ngpu/addons200\",')",
                    "after = before.replace(needle, 'extensions144[] = \"/private/var/ngpu/addons205\",')")
text = text.replace('gpu200-bundle.patch', 'gpu205-bundle.patch')
text = text.replace('Staged200 signed plugin', 'Staged205 signed plugin')
(workspace / 'work/userspace205.py').write_text(text)
baseline(board / 'package/GtsUserdataGpu169.h')

for name in ('build', 'compact', 'pack', 'pack-audio'):
    text = (workspace / f'work/{name}204.py').read_text()
    for old, new in [('gpu204', 'gpu205'), ('kernel204', 'kernel205'),
                     ('metadata204', 'metadata205'), ('baseline204', 'baseline205'),
                     ('make_payload204', 'make_payload205'), ('reload_layout204', 'reload_layout205'),
                     ('pack-audio204.py', 'pack-audio205.py'), ('PUBLISHED204', 'PUBLISHED205'),
                     ('v204', 'v205')]:
        text = text.replace(old, new)
    (workspace / f'work/{name}205.py').write_text(text)
(out / 'change.json').write_text(json.dumps(dict(parent=204,userspace_changed=True,
    primer='upstream PrimeShaders.h, 73d582f',scope='QuartzCore default.metallib',
    after_first_presented_frame=True,idle_only=True,forced_busy_compile=False,fixed_boot_delay=False,
    previous_record_warming_preserved=True,telemetry_added=True,hardware_tested=False),indent=2))
print('Staged205 focused persistent QuartzCore priming, strict idle gate and Metal cache telemetry',flush=True)
