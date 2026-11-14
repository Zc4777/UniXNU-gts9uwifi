from pathlib import Path
import difflib
import hashlib
import json
import plistlib
import shutil
import struct
import subprocess
import zlib

workspace = Path(__file__).resolve().parents[1]
out = workspace / 'work/gpu199'
prior = workspace / 'work/gpu198'
root = Path.home() / 'unixnu-work'
core = root / 'UniXNU'
board = root / 'UniXNU-gts9uwifi'
stage = root / 'tools/gts-turnip199'
for name in ('kernel', 'metadata', 'sources', 'userspace'):
    (out / name).mkdir(parents=True, exist_ok=True)
for name in ('payload.img', 'unixnu.toml', 'kernel.macho.gpuaddon', 'kernel.macho.trustcache', 'kernel.macho.adt', 'checks.json'):
    shutil.copyfile(prior / 'metadata' / name, out / 'metadata' / name)
shutil.copyfile(prior / 'firmware.json', out / 'firmware.json')
toolchain = workspace.parents[1] / '2026-11-11/f-tab-s9-ultra-wifi/work/gpu-user-v113/toolchain'
sdk = toolchain / 'iPhoneOS16.5.sdk'
userspace = out / 'userspace'
turnip = userspace / 'libgts_turnip199.dylib'
shutil.copyfile(stage / 'build/mesa-tu-ios/src/freedreno/vulkan/libvulkan_freedreno.dylib', turnip)
subprocess.run(['llvm-strip', '-x', str(turnip)], check=True)
subprocess.run(['llvm-install-name-tool-18', '-id', '@loader_path/' + turnip.name, str(turnip)], check=True)
subprocess.run([str(toolchain / 'ldid/ldid'), '-Cadhoc', '-S', '-Iorg.blu-sharky.turnip', str(turnip)], check=True)
source_path = board / 'package/GtsDesktopPlugin144.mm'
baseline = out / 'sources/GtsDesktopPlugin144.before199.mm'
if not baseline.exists():
    shutil.copyfile(source_path, baseline)
source = baseline.read_text()
assert source.count('setenv("TU_DEBUG","sysmem,nocb",1)') == 1
source = source.replace('setenv("TU_DEBUG","sysmem,nocb",1)', 'setenv("TU_DEBUG","nocb",1)')
assert source.count('GTSCOLOUR161 TU_DEBUG=sysmem,nocb BGRA-GMEM-transfers=off') == 1
source = source.replace('GTSCOLOUR161 TU_DEBUG=sysmem,nocb BGRA-GMEM-transfers=off',
    'GTSCOLOUR199 render-mode=auto concurrent-binning=off GMEM-memory-side-swap=upstream')
assert source.count('"libvulkan_freedreno.dylib"') == 1
source = source.replace('"libvulkan_freedreno.dylib"', '"libgts_turnip199.dylib"')
source = source.replace('GTSMETAL194 upstream=73d582f flow=3 single-sample=1 compile-on-caller=1',
    'GTSMETAL199 upstream=73d582f Turnip=199 flow=3 single-sample=1 compile-on-caller=1')
source_path.write_text(source)
(out / 'sources/GtsDesktopPlugin144.mm').write_text(source)
plugin = userspace / 'NativeAdrenoMetal'
plugin_object = userspace / 'GtsDesktopPlugin144.o'
common = ['/usr/bin/clang++', '-target', 'arm64-apple-ios17.0', '-isysroot', str(sdk), '-std=c++17', '-O2',
    '-I', str(root / 'tools/gts-metal194/drivers/AdrenoMetal'), '-I', str(board / 'package'),
    '-I', str(core / 'drivers/Adreno740'), '-I', str(core / '.cache/mesa-work/include')]
subprocess.run(common + ['-fobjc-arc', '-fblocks', '-include', str(board / 'package/GtsMetalSdk136.h'),
    '-c', str(source_path), '-o', str(plugin_object)], check=True)
frontend = workspace / 'work/gpu194/userspace'
subprocess.run(common + ['--ld-path=/usr/lib/llvm-18/bin/ld64.lld', '-mlinker-version=951', '-bundle',
    str(plugin_object), str(frontend / 'NativeBridgeMetalFrontend.o'), '-L', str(frontend), '-lgts_metal_bridge194',
    '-lobjc', '-framework', 'Foundation', '-framework', 'Metal', '-framework', 'IOSurface',
    '-Wl,-dead_strip', '-Wl,-no_adhoc_codesign', '-o', str(plugin)], check=True)
subprocess.run([str(toolchain / 'ldid/ldid'), '-Cadhoc', '-S', '-Iorg.unixnu.NativeAdrenoMetal', str(plugin)], check=True)

verifier_path = workspace.parents[1] / '2026-11-12/f-tab-s9-ultra-wifi/work/signature146.py'
context = {}
exec(compile(verifier_path.read_text().replace('kind in (2,8)', 'kind in (2,6,8)'), str(verifier_path), 'exec'), context)
old_plugin = workspace / 'work/gpu194/userspace/NativeAdrenoMetal'
dependencies = ['@loader_path/libgts_metal_bridge194.dylib'] + context['EXPECTED_METAL_LIBS'][1:]
old_signature = context['verify'](old_plugin, 'org.unixnu.NativeAdrenoMetal', None, dependencies)
plugin_signature = context['verify'](plugin, 'org.unixnu.NativeAdrenoMetal', None, dependencies)
# The linked SDK controls imports; retain them in the package's provenance.
raw = turnip.read_bytes()
at = 32; libraries = []
for _ in range(struct.unpack_from('<I', raw, 16)[0]):
    command, length = struct.unpack_from('<II', raw, at)
    if command in (0xc, 0x80000018, 0x8000001f):
        offset = struct.unpack_from('<I', raw, at + 8)[0]
        libraries.append(raw[at + offset:raw.index(0, at + offset)].decode())
    at += length
assert libraries and all(path.startswith('/usr/lib/') or path.startswith('/System/Library/') for path in libraries)
turnip_signature = context['verify'](turnip, 'org.blu-sharky.turnip', None, libraries)

addon_path = out / 'metadata/kernel.macho.gpuaddon'
addon = addon_path.read_bytes();at = 24;files = []
for _ in range(struct.unpack_from('<I', addon, 8)[0]):
    length, mode, size, packed = struct.unpack_from('<IIQQ', addon, at);at += 24
    name = addon[at:at + length - 1].decode();at += (length + 7) & ~7
    data = zlib.decompress(addon[at:at + packed]);at += (packed + 7) & ~7
    assert len(data) == size
    if name.endswith('/libvulkan_freedreno_gmem166.dylib'):
        name = name.rsplit('/', 1)[0] + '/libgts_turnip199.dylib';data = turnip.read_bytes()
    elif name.endswith('/NativeAdrenoMetal.bundle/NativeAdrenoMetal'):
        data = plugin.read_bytes()
    elif name.endswith('/NativeAdrenoMetal.bundle/Info.plist'):
        info = plistlib.loads(data);info['CFBundleVersion'] = '199';data = plistlib.dumps(info)
    name = name.replace('addons/NativeAdrenoMetal.bundle/', 'addons199/NativeAdrenoMetal.bundle/')
    files.append((name, mode, data))
assert at == len(addon) and len(files) == 18
assert any(name.endswith('/libgts_turnip199.dylib') for name, _, _ in files)
body = bytearray()
for name, mode, data in files:
    key = name.encode() + b'\0';packed = zlib.compress(data, 9)
    body += struct.pack('<IIQQ', len(key), mode, len(data), len(packed))
    body += key + bytes(-len(key) % 8) + packed + bytes(-len(packed) % 8)
addon = b'NGPUADD2' + struct.pack('<IIQ', 18, 0, 24 + len(body)) + body
assert len(addon) < 16 * 1024 * 1024
addon_path.write_bytes(addon)
trust_path = out / 'metadata/kernel.macho.trustcache'
trust = trust_path.read_bytes();starts = list(struct.unpack_from('<5I', trust, 4)) + [len(trust)]
modules = [trust[starts[i]:starts[i+1]] for i in range(5)]
owner = modules[1];entries = {owner[at:at+20]: owner[at:at+24] for at in range(24, len(owner), 24)}
role = entries.pop(bytes.fromhex(old_signature['cdhash']))[20:]
digest = bytes.fromhex(plugin_signature['cdhash']);entries[digest] = digest + role
digest = bytes.fromhex(turnip_signature['cdhash']);entries[digest] = digest + bytes([2,0,0,0])
modules[1] = owner[:20] + struct.pack('<I', len(entries)) + b''.join(entries[key] for key in sorted(entries))
starts = [];at = 24
for module in modules:
    starts.append(at);at += len(module)
trust_path.write_bytes(struct.pack('<6I', 5, *starts) + b''.join(modules))

layout = json.loads((prior / 'metadata/reload-layout.json').read_text())
kernel_offset = json.loads((prior / 'firmware-final/manifest.json').read_text())['payload']['kernel_offset_bytes']
old_allocation = (layout['boot_bytes'] + 1023) // 1024 * 1024
new_allocation = (len(addon) + 1023) // 1024 * 1024
delta_clusters = (old_allocation - new_allocation) // 1024
layout.update(boot_bytes=len(addon), boot_sha256=hashlib.sha256(addon).hexdigest(),
    addon_payload_offset=kernel_offset - new_allocation,
    addon_boot_offset=layout['ramdisk_start'] + kernel_offset - new_allocation,
    addon_first_cluster=layout['addon_first_cluster'] + delta_clusters)
(out / 'metadata/reload-layout.json').write_text(json.dumps(layout, indent=2))
header = board / 'package/GtsUserdataGpu169.h'
baseline = out / 'sources/GtsUserdataGpu169.before199.h'
if not baseline.exists():
    shutil.copyfile(header, baseline)
source = baseline.read_text()
import re
source, count = re.subn(r'gtsBootHash197\[32\]=\{[^}]+\}', 'gtsBootHash197[32]={' +
    ','.join(f'0x{x:02x}' for x in hashlib.sha256(addon).digest()) + '}', source)
assert count == 1
for key, value in (('gtsBootBytes197', len(addon)), ('gtsBootAddon197', layout['addon_boot_offset'])):
    source, count = re.subn(key + r'=\d+ULL', key + '=' + str(value) + 'ULL', source)
    assert count == 1
header.write_text(source);(out / 'sources/GtsUserdataGpu169.h').write_text(source)
xnu = core / 'out/gts9uwifi/ipados-17.7.11-21H461/gts9uwifi/tree/.cache/xnu-work/bsd/kern/kern_exec.c'
baseline = out / 'sources/kern_exec.before199.c'
if not baseline.exists():
    shutil.copyfile(xnu, baseline)
before = baseline.read_text()
needle = 'extensions144[] = "/private/var/ngpu/addons",'
assert before.count(needle) == 1
after = before.replace(needle, 'extensions144[] = "/private/var/ngpu/addons199",')
patch_name = 'zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz-gpu199-bundle.patch'
(board / 'patches/xnu' / patch_name).write_text(''.join(difflib.unified_diff(before.splitlines(True),
    after.splitlines(True), fromfile='a/bsd/kern/kern_exec.c', tofile='b/bsd/kern/kern_exec.c')))
series = board / 'patches/xnu/series';text = series.read_text()
if patch_name not in text:
    series.write_text(text.rstrip() + '\n' + patch_name + '\n')
(out / 'sources/kern_exec.c').write_text(after)
for name in ('build', 'compact', 'pack', 'pack-audio'):
    (workspace / f'work/{name}199.py').write_text((workspace / f'work/{name}198.py').read_text().replace('198', '199'))
(out / 'userspace-build.json').write_text(json.dumps(dict(plugin=plugin_signature, turnip=turnip_signature,
    turnip_imports=libraries, source=json.loads((out / 'turnip-source.json').read_text()),
    flow=3, render_mode='auto', concurrent_binning=False, addon_bytes=len(addon), hardware_tested=False), indent=2))
print('Staged199 paired latest Turnip/Metal in distinct bundle; addon18/merged20, SHA/offset updated', layout, flush=True)
