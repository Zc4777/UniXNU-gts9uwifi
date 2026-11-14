from pathlib import Path
import json
import shutil
import subprocess

workspace = Path(__file__).resolve().parents[1]
out = workspace / 'work/gpu194'
root = Path.home() / 'unixnu-work'
board = root / 'UniXNU-gts9uwifi'
previous = workspace / 'work/wifi193'
for name in ('kernel', 'metadata', 'sources', 'userspace'):
    (out / name).mkdir(parents=True, exist_ok=True)
for name in ('payload.img', 'unixnu.toml'):
    shutil.copyfile(previous / 'metadata' / name, out / 'metadata' / name)
shutil.copyfile(previous / 'firmware.json', out / 'firmware.json')


def baseline(path):
    saved = out / 'sources' / (path.name + '.baseline')
    if not saved.exists():
        shutil.copyfile(path, saved)
    return saved.read_text()


def replace(source, old, new):
    assert source.count(old) == 1, old
    return source.replace(old, new)


platform = root / 'UniXNU/drivers/ArmDTPlatform/ArmDTPlatform.cpp'
baseline(platform)
revision = subprocess.check_output(['git', '-C', str(platform.parent), 'rev-parse', 'origin/main'], text=True).strip()
assert revision == 'e8bd8d5de395c6cbc00d762c1bef57dbd15a448d'
platform_source = subprocess.check_output(['git', '-C', str(platform.parent), 'show', revision + ':ArmDTPlatform.cpp'], text=True)
platform.write_text(platform_source)
(out / 'sources/ArmDTPlatform.cpp').write_text(platform_source)

path = board / 'package/GtsGpuDcvs164.h'
policy = baseline(path)
policy = replace(policy, 'constexpr unsigned Floor = 3;', 'constexpr unsigned Floor = 1;')
policy = replace(policy, '''    if (touch)
        state.touchUntilUs = nowUs + 1000000;
    if (nowUs < state.touchUntilUs)
        return {Top, Touch};''', '''    // A touch requests a brief interactive floor, not one second at maximum.
    // Sustained measured work still selects Top through Saturated/Load above.
    if (touch)
        state.touchUntilUs = nowUs + 80000;
    if (nowUs < state.touchUntilUs && result.level < 5)
        return {5, Touch};''')
policy = replace(policy, 'const unsigned wake = levelFor(MHz[current] * 2 > 578 ? MHz[current] * 2 : 578);',
    'const unsigned wake = 4; // Fixed 401 MHz wake floor; never compound the last vote.')
path.write_text(policy)
(out / 'sources' / path.name).write_text(policy)

launcher_path = board / 'package/GtsGpuBootLauncher120.cpp'
launcher = baseline(launcher_path)
launcher = replace(launcher, 'static int wifiSupervisor193() {',
    'extern "C" void gts_network_probe194_start(void);\nstatic int wifiSupervisor193() {\n gts_network_probe194_start();')
launcher_path.write_text(launcher)
(out / 'sources' / launcher_path.name).write_text(launcher)
shutil.copyfile(workspace / 'work/GtsNetwork194.mm', board / 'package/GtsNetwork194.mm')

plugin_path = board / 'package/GtsDesktopPlugin144.mm'
plugin = baseline(plugin_path)
plugin = replace(plugin, 'line144("GTSCOLOUR161 TU_DEBUG=sysmem,nocb BGRA-GMEM-transfers=off");', '''line144("GTSCOLOUR161 TU_DEBUG=sysmem,nocb BGRA-GMEM-transfers=off");
  // Upstream73d582f work placement and runtime compiler policy, iOS17 ABI.
  // No background pipeline warmup while measuring this thermal correction.
  setenv("NATIVE_METAL_FLOW","3",1);
  setenv("METAL2VULKAN_COMPILE_ON_ASKING_THREAD","1",1);
  setenv("NATIVE_METAL_SINGLE_SAMPLE","1",1);
  unsetenv("SHENG_DIAG");unsetenv("SHENG_GPU_TRACE");
  line144("GTSMETAL194 upstream=73d582f flow=3 single-sample=1 compile-on-caller=1");''')
plugin_path.write_text(plugin)
(out / 'sources' / plugin_path.name).write_text(plugin)
(out / 'sources/changes.json').write_text(json.dumps({'platform_upstream': revision,
    'idle_mhz': 220, 'touch_floor_mhz': 475, 'touch_hold_ms': 80, 'wake_floor_mhz': 401,
    'saturated_mhz': 680, 'metal_flow_bits': 3, 'pipeline_background_warmup': False,
    'wifi193_association_preserved': True, 'network_diagnostics': 'HTTP gateway, DNS/HTTP, HTTPS and WebKit processes',
    'hardware_tested': False}, indent=2))
print('Staged194 upstream calendar, measured-load GPU boost, Metal flow3 and bounded network diagnosis', flush=True)
