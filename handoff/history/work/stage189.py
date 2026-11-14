from pathlib import Path
import difflib
import shutil

workspace = Path(__file__).resolve().parents[1]
previous = workspace / 'work/wifi188'
out = workspace / 'work/wifi189'
root = Path.home() / 'unixnu-work'
board = root / 'UniXNU-gts9uwifi'
package = board / 'package'
for name in ('kernel', 'metadata', 'sources', 'userspace'):
    (out / name).mkdir(parents=True, exist_ok=True)
for name in ('payload.img', 'checks.json', 'unixnu.toml'):
    shutil.copyfile(previous / 'metadata' / name, out / 'metadata' / name)
shutil.copyfile(previous / 'firmware.json', out / 'firmware.json')


def baseline(path):
    saved = out / 'sources' / (path.stem + '.baseline' + path.suffix)
    if not saved.exists():
        shutil.copyfile(path, saved)
    return saved.read_text()


def replace(source, old, new):
    assert source.count(old) == 1, old
    return source.replace(old, new)


net = (workspace / 'work/wifi176/refs/sheng/package/WifiNet.cpp').read_text()
net = net.replace('extern "C" int boot_kthread_report(const char *name, char *out, unsigned size);   // BootUiTraceProbe.c\n', '')
net = net.replace('extern "C" unsigned boot_cpu_kick(char *out, unsigned size);                      // BootUiTraceProbe.c\n', '')
start = net.index('    // Where the interface\'s input thread stands')
end = net.index('\n  }', start)
net = net[:start] + net[end:]
start = net.index('void check_input() {')
end = net.index('// IOKit\'s busy services:', start)
net = net[:start] + net[end:]
net = replace(net, '    check_input(); if (second % 10 == 0)', '    if (second % 10 == 0)')
net += '\n__asm__(".globl _gts_wifi_net_static_init189\\n.set _gts_wifi_net_static_init189, __GLOBAL__sub_I_GtsWifiNet189.cpp");\n'
(package / 'GtsWifiNet189.cpp').write_text(net)
(out / 'sources/GtsWifiNet189.cpp').write_text(net)

runtime_path = package / 'GtsWifiRuntime178.cpp'
runtime = baseline(runtime_path)
runtime = replace(runtime, '#include "nw_abi.h"', '''#include "nw_abi.h"
#include <mach/kmod.h>
#include <libkern/OSKextLib.h>
#include <stdarg.h>
extern "C" kmod_info_t g_kernel_kmod_info;
extern "C" void gts_wifi_net_static_init189(void);
extern "C" void sheng_wifi_net_start(const uint8_t *);''')
point = 'char macText[32];size_t macBytes;'
runtime = replace(runtime, point, '''bool networkStarted;
bool startNetwork189(const uint8_t *mac) {
 void *handle = OSMetaClass::preModLoad(g_kernel_kmod_info.name);
 if (!handle) return false;
 gts_wifi_net_static_init189();
 const OSReturn result = OSMetaClass::postModLoad(handle);
 kprintf("GTSWIFI189 network-classes=%x\\n", result);
 if (result) return false;
 sheng_wifi_net_start(mac);
 networkStarted = true;
 return true;
}
''' + point)
runtime = replace(runtime, 'powered=true;readyAt=nowMs();nw_wifi_power(1);',
                  'if (!networkStarted && !startNetwork189(s.mac)) park("network-classes");powered=true;readyAt=nowMs();nw_wifi_power(1);')
runtime += '''
extern "C" void native_wifi_logf(int level, const char *format, ...) {
 char line[192]; va_list arguments;
 va_start(arguments, format); vsnprintf(line, sizeof(line), format, arguments); va_end(arguments);
 pLog(level, line);
}
extern "C" void sheng_wifi_wake(void) {
 __atomic_store_n(&msiWake, 1u, __ATOMIC_RELEASE);
 thread_wakeup(event_t(&msiWake));
}
extern "C" int sheng_wifi_file(const char *name, const uint8_t **data, size_t *length) {
 return fwGet(name, data, length);
}
'''
runtime_path.write_text(runtime)
(out / 'sources' / runtime_path.name).write_text(runtime)

builder_path = board / 'scripts/build-gts-legacy-display.py'
builder = baseline(builder_path)
builder = replace(builder, "'GtsWifiRuntime178']:", "'GtsWifiRuntime178','GtsWifiNet189']:")
builder = replace(builder, "['GtsBacklight170','ShengAudioService']", "['GtsBacklight170','ShengAudioService','GtsWifiNet189']")
builder_path.write_text(builder)
(out / 'sources' / builder_path.name).write_text(builder)

# New files are installed by the existing persistent Data addon before launchd.
xnu = root / 'UniXNU/out/gts9uwifi/ipados-17.7.11-21H461/gts9uwifi/tree/.cache/xnu-work/bsd/kern/kern_exec.c'
original = baseline(xnu)
updated = original.replace('native_gpu_addon_files != 16)', 'native_gpu_addon_files != 16 && native_gpu_addon_files != 17)')
updated = updated.replace('native_gpu_addon_files == 16)', 'native_gpu_addon_files == 16 || native_gpu_addon_files == 17)')
assert updated != original
patch_name = 'zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz-wifi189.patch'
(board / 'patches/xnu' / patch_name).write_text(''.join(difflib.unified_diff(
    original.splitlines(True), updated.splitlines(True), fromfile='a/bsd/kern/kern_exec.c', tofile='b/bsd/kern/kern_exec.c')))
series = board / 'patches/xnu/series'
entries = series.read_text()
if patch_name not in entries:
    series.write_text(entries.rstrip() + '\n' + patch_name + '\n')
