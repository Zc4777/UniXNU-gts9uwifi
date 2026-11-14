"""Package the already current upstream Metal/Turnip pair with the v200 runtime."""
from pathlib import Path
import difflib
import hashlib
import json
import plistlib
import re
import shutil
import struct
import subprocess
import zlib

workspace = Path(__file__).resolve().parents[1]
out = workspace / 'work/gpu200'
prior = workspace / 'work/gpu199'
root = Path.home() / 'unixnu-work'
board = root / 'UniXNU-gts9uwifi'
userspace = out / 'userspace'
userspace.mkdir(exist_ok=True)
toolchain = workspace.parents[1] / '2026-11-11/f-tab-s9-ultra-wifi/work/gpu-user-v113/toolchain'
sdk = toolchain / 'iPhoneOS16.5.sdk'

source = (out / 'before200/board/package/GtsDesktopPlugin144.mm').read_text()
assert source.count('setenv("TU_DEBUG","nocb",1)') == 1
source = source.replace('setenv("TU_DEBUG","nocb",1)', 'unsetenv("TU_DEBUG")')
source = source.replace('GTSCOLOUR199 render-mode=auto concurrent-binning=off GMEM-memory-side-swap=upstream',
    'GTSCOLOUR200 render-mode=auto concurrent-binning=upstream GMEM-memory-side-swap=upstream')
source = source.replace('// No background pipeline warmup while measuring this thermal correction.',
    '// Restore the complete upstream work-placement and pipeline warm pass.')
assert source.count('setenv("NATIVE_METAL_FLOW","3",1)') == 1
source = source.replace('setenv("NATIVE_METAL_FLOW","3",1)', 'unsetenv("NATIVE_METAL_FLOW")')
source = source.replace('GTSMETAL199 upstream=73d582f Turnip=199 flow=3 single-sample=1 compile-on-caller=1',
    'GTSMETAL200 upstream=73d582f Turnip=199 flow=7 single-sample=1 compile-on-caller=1')
source_path = board / 'package/GtsDesktopPlugin144.mm'
source_path.write_text(source)
(out / 'sources/GtsDesktopPlugin144.mm').write_text(source)
plugin = userspace / 'NativeAdrenoMetal'
plugin_object = userspace / 'GtsDesktopPlugin144.o'
common = ['/usr/bin/clang++', '-target', 'arm64-apple-ios17.0', '-isysroot', str(sdk), '-std=c++17', '-O2',
    '-I', str(root / 'tools/gts-upstream200/AdrenoMetal'), '-I', str(board / 'package'),
    '-I', str(root / 'tools/gts-upstream200/Adreno740'), '-I', str(root / 'UniXNU/.cache/mesa-work/include')]
subprocess.run(common + ['-fobjc-arc', '-fblocks', '-include', str(board / 'package/GtsMetalSdk136.h'),
    '-c', str(source_path), '-o', str(plugin_object)], check=True)
frontend = workspace / 'work/gpu194/userspace'
subprocess.run(common + ['--ld-path=/usr/lib/llvm-18/bin/ld64.lld', '-mlinker-version=951', '-bundle',
    str(plugin_object), str(frontend / 'NativeBridgeMetalFrontend.o'), '-L', str(frontend), '-lgts_metal_bridge194',
    '-lobjc', '-framework', 'Foundation', '-framework', 'Metal', '-framework', 'IOSurface',
    '-Wl,-dead_strip', '-Wl,-no_adhoc_codesign', '-o', str(plugin)], check=True)
subprocess.run([str(toolchain / 'ldid/ldid'), '-Cadhoc', '-S', '-Iorg.unixnu.NativeAdrenoMetal', str(plugin)], check=True)

# Extract the SHA256 CodeDirectory identity needed by the signed trust module.
raw = plugin.read_bytes()
at = 32
signature = None
for _ in range(struct.unpack_from('<I', raw, 16)[0]):
    command, size = struct.unpack_from('<II', raw, at)
    if command == 0x1d:
        offset, length = struct.unpack_from('<II', raw, at + 8)
        signature = raw[offset:offset + length]
    at += size
assert signature is not None
magic, length, count = struct.unpack_from('>III', signature)
assert magic == 0xfade0cc0
cdhash = None
for i in range(count):
    slot, offset = struct.unpack_from('>II', signature, 12 + 8 * i)
    magic, size = struct.unpack_from('>II', signature, offset)
    if magic == 0xfade0c02 and signature[offset + 37] == 2:
        cdhash = hashlib.sha256(signature[offset:offset + size]).digest()[:20]
assert cdhash is not None

addon = (prior / 'metadata/kernel.macho.gpuaddon').read_bytes()
at = 24
files = []
for _ in range(struct.unpack_from('<I', addon, 8)[0]):
    length, mode, size, packed = struct.unpack_from('<IIQQ', addon, at)
    at += 24
    name = addon[at:at + length - 1].decode()
    at += (length + 7) & ~7
    data = zlib.decompress(addon[at:at + packed])
    at += (packed + 7) & ~7
    assert len(data) == size
    if name.endswith('/NativeAdrenoMetal.bundle/NativeAdrenoMetal'):
        data = plugin.read_bytes()
    elif name.endswith('/NativeAdrenoMetal.bundle/Info.plist'):
        info = plistlib.loads(data)
        info['CFBundleVersion'] = '200'
        data = plistlib.dumps(info)
    name = name.replace('addons199/NativeAdrenoMetal.bundle/', 'addons200/NativeAdrenoMetal.bundle/')
    files.append((name, mode, data))
assert at == len(addon) and len(files) == 18
body = bytearray()
for name, mode, data in files:
    key = name.encode() + b'\0'
    packed = zlib.compress(data, 9)
    body += struct.pack('<IIQQ', len(key), mode, len(data), len(packed))
    body += key + bytes(-len(key) % 8) + packed + bytes(-len(packed) % 8)
addon = b'NGPUADD2' + struct.pack('<IIQ', 18, 0, 24 + len(body)) + body
assert len(addon) < 16 * 1024 * 1024
(out / 'metadata/kernel.macho.gpuaddon').write_bytes(addon)

trust = (prior / 'metadata/kernel.macho.trustcache').read_bytes()
starts = list(struct.unpack_from('<5I', trust, 4)) + [len(trust)]
modules = [trust[starts[i]:starts[i+1]] for i in range(5)]
owner = modules[1]
entries = {owner[at:at+20]: owner[at:at+24] for at in range(24, len(owner), 24)}
old = json.loads((prior / 'userspace-build.json').read_text())
role = entries.pop(bytes.fromhex(old['plugin']['cdhash']))[20:]
entries[cdhash] = cdhash + role
modules[1] = owner[:20] + struct.pack('<I', len(entries)) + b''.join(entries[key] for key in sorted(entries))
starts = []
at = 24
for module in modules:
    starts.append(at)
    at += len(module)
(out / 'metadata/kernel.macho.trustcache').write_bytes(struct.pack('<6I', 5, *starts) + b''.join(modules))

layout = json.loads((prior / 'metadata/reload-layout.json').read_text())
kernel_offset = json.loads((prior / 'firmware-final/manifest.json').read_text())['payload']['kernel_offset_bytes']
old_allocation = (layout['boot_bytes'] + 1023) // 1024 * 1024
new_allocation = (len(addon) + 1023) // 1024 * 1024
layout.update(boot_bytes=len(addon), boot_sha256=hashlib.sha256(addon).hexdigest(),
    addon_payload_offset=kernel_offset - new_allocation,
    addon_boot_offset=layout['ramdisk_start'] + kernel_offset - new_allocation,
    addon_first_cluster=layout['addon_first_cluster'] + (old_allocation - new_allocation) // 1024)
(out / 'metadata/reload-layout.json').write_text(json.dumps(layout, indent=2))
header = board / 'package/GtsUserdataGpu169.h'
source = (out / 'before200/board/package/GtsUserdataGpu169.h').read_text()
source, count = re.subn(r'gtsBootHash197\[32\]=\{[^}]+\}', 'gtsBootHash197[32]={' +
    ','.join(f'0x{x:02x}' for x in hashlib.sha256(addon).digest()) + '}', source)
assert count == 1
for key, value in (('gtsBootBytes197', len(addon)), ('gtsBootAddon197', layout['addon_boot_offset'])):
    source, count = re.subn(key + r'=\d+ULL', key + '=' + str(value) + 'ULL', source)
    assert count == 1
header.write_text(source)
(out / 'sources/GtsUserdataGpu169.h').write_text(source)

xnu = root / 'UniXNU/out/gts9uwifi/ipados-17.7.11-21H461/gts9uwifi/tree/.cache/xnu-work/bsd/kern/kern_exec.c'
before_path = out / 'sources/kern_exec.before200.c'
if not before_path.exists():
    shutil.copyfile(xnu, before_path)
before = before_path.read_text()
needle = 'extensions144[] = "/private/var/ngpu/addons199",'
assert before.count(needle) == 1
after = before.replace(needle, 'extensions144[] = "/private/var/ngpu/addons200",')
patch_name = 'zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz-gpu200-bundle.patch'
(board / 'patches/xnu' / patch_name).write_text(''.join(difflib.unified_diff(before.splitlines(True),
    after.splitlines(True), fromfile='a/bsd/kern/kern_exec.c', tofile='b/bsd/kern/kern_exec.c')))
series = board / 'patches/xnu/series'
text = series.read_text()
if patch_name not in text:
    series.write_text(text.rstrip() + '\n' + patch_name + '\n')
(out / 'sources/kern_exec.c').write_text(after)
(out / 'userspace-build.json').write_text(json.dumps(dict(plugin_cdhash=cdhash.hex(),
    metal_commit='73d582fd4d5772b1f5fa83581a25077a16f2b6cd', turnip=old['turnip'],
    flow=7, render_mode='auto', concurrent_binning='upstream', addon_bytes=len(addon),
    hardware_tested=False), indent=2))
print('Staged200 signed plugin upstream flow=7, Turnip default binning, fresh bundle path', layout, flush=True)
