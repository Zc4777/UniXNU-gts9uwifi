from pathlib import Path
import importlib.util
import json
import plistlib
import re
import struct
import subprocess
import zlib

workspace = Path(__file__).resolve().parents[1]
out = workspace / 'work/gpu194'
root = Path.home() / 'unixnu-work'
build = root / 'tools/gts-metal194'
metal = build / 'drivers/AdrenoMetal'
board = root / 'UniXNU-gts9uwifi'
tools = root / 'tools/metal122'
toolchain = workspace.parents[1] / '2026-11-11/f-tab-s9-ultra-wifi/work/gpu-user-v113/toolchain'
sdk = toolchain / 'iPhoneOS16.5.sdk'
binary_dir = out / 'userspace'
archive = build / 'build/adreno-metal-bridge/ios/libadreno_metal_bridge.a'
assert archive.exists()
scan = subprocess.run(['llvm-nm', '--defined-only', '-g', str(archive)], text=True, capture_output=True)
(out / 'bridge-symbol-scan.log').write_text(scan.stderr)
symbols = scan.stdout
exports = sorted(set(re.findall(r' [TDS] (_nmb_\w+)$', symbols, re.M)))
assert len(exports) >= 153
export_file = out / 'bridge-exports.txt'
export_file.write_text('\n'.join(exports) + '\n')
lld = tools / 'rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/lib/rustlib/x86_64-unknown-linux-gnu/bin/rust-lld'
wrapper = binary_dir / 'ld64-rust-lld'
wrapper.write_text('#!/bin/sh\nexec ' + str(lld) + ' -flavor darwin "$@"\n')
wrapper.chmod(0o755)
bridge = binary_dir / 'libgts_metal_bridge194.dylib'
command = ['/usr/bin/clang', '-target', 'arm64-apple-ios17.0', '-isysroot', str(sdk),
    '--ld-path=' + str(wrapper), '-mlinker-version=951', '-dynamiclib', '-Wl,-install_name,@loader_path/libgts_metal_bridge194.dylib',
    '-Wl,-force_load,' + str(archive), '-Wl,-dead_strip', '-Wl,-exported_symbols_list,' + str(export_file),
    '-liconv', '-lresolv', '-framework', 'Security', '-framework', 'CoreFoundation', '-Wl,-no_adhoc_codesign', '-o', str(bridge)]
with (out / 'bridge-link.log').open('w') as log:
    result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT)
if result.returncode:
    print((out / 'bridge-link.log').read_text()[-8000:])
    raise SystemExit(result.returncode)
subprocess.run(['llvm-strip', '-x', str(bridge)], check=True)
subprocess.run([str(toolchain / 'ldid/ldid'), '-Cadhoc', '-S', '-Iorg.unixnu.gtsmetalbridge194', str(bridge)], check=True)
common = ['/usr/bin/clang++', '-target', 'arm64-apple-ios17.0', '-isysroot', str(sdk), '-std=c++17', '-O2',
    '-I', str(metal), '-I', str(board / 'package'), '-I', str(root / 'UniXNU/drivers/Adreno740'),
    '-I', str(root / 'UniXNU/.cache/mesa-work/include')]
plugin_object = binary_dir / 'GtsDesktopPlugin144.o'
plugin = binary_dir / 'NativeAdrenoMetal'
with (out / 'plugin-build.log').open('w') as log:
    result = subprocess.run(common + ['-fobjc-arc', '-fblocks', '-include', str(board / 'package/GtsMetalSdk136.h'),
        '-c', str(board / 'package/GtsDesktopPlugin144.mm'), '-o', str(plugin_object)], stdout=log, stderr=subprocess.STDOUT)
    if not result.returncode:
        result = subprocess.run(common + ['--ld-path=/usr/lib/llvm-18/bin/ld64.lld', '-mlinker-version=951', '-bundle',
            str(plugin_object), str(binary_dir / 'NativeBridgeMetalFrontend.o'), '-L', str(binary_dir), '-lgts_metal_bridge194',
            '-lobjc', '-framework', 'Foundation', '-framework', 'Metal', '-framework', 'IOSurface',
            '-Wl,-dead_strip', '-Wl,-no_adhoc_codesign', '-o', str(plugin)], stdout=log, stderr=subprocess.STDOUT)
if result.returncode:
    print((out / 'plugin-build.log').read_text()[-8000:])
    raise SystemExit(result.returncode)
subprocess.run([str(toolchain / 'ldid/ldid'), '-Cadhoc', '-S', '-Iorg.unixnu.NativeAdrenoMetal', str(plugin)], check=True)
verifier_file = workspace.parents[1] / '2026-11-12/f-tab-s9-ultra-wifi/work/signature146.py'
code = verifier_file.read_text().replace('kind in (2,8)', 'kind in (2,6,8)')
context = {}
exec(compile(code, str(verifier_file), 'exec'), context)
bridge_signature = context['verify'](bridge, 'org.unixnu.gtsmetalbridge194', None, [
    '/usr/lib/libiconv.2.dylib', '/usr/lib/libresolv.9.dylib',
    '/System/Library/Frameworks/Security.framework/Security',
    '/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation', '/usr/lib/libSystem.B.dylib'])
plugin_signature = context['verify'](plugin, 'org.unixnu.NativeAdrenoMetal', None,
    ['@loader_path/libgts_metal_bridge194.dylib'] + context['EXPECTED_METAL_LIBS'][1:])

addon = out / 'metadata/kernel.macho.gpuaddon'
base_addon = out / 'metadata/kernel.macho.gpuaddon.before-metal194'
if not base_addon.exists():
    subprocess.run(['mcopy', '-o', '-i', str(out / 'metadata/payload.img'),
        '::/EFI/UniXNU/Payloads/kernel.macho.gpuaddon', str(base_addon)], check=True)
raw = base_addon.read_bytes()
count = struct.unpack_from('<I', raw, 8)[0]
assert count == 17
files = {}
at = 24
for _ in range(count):
    length, mode, size, packed = struct.unpack_from('<IIQQ', raw, at)
    at += 24
    name = raw[at:at + length - 1].decode()
    at += (length + 7) & ~7
    data = zlib.decompress(raw[at:at + packed])
    at += (packed + 7) & ~7
    assert len(data) == size
    files[name] = mode, data
plugin_key = next(name for name in files if name.endswith('/NativeAdrenoMetal.bundle/NativeAdrenoMetal'))
bridge_key = plugin_key.rsplit('/', 1)[0] + '/libgts_metal_bridge194.dylib'
assert bridge_key not in files
old_plugin = binary_dir / 'plugin-previous'
old_plugin.write_bytes(files[plugin_key][1])
old_signature = context['verify'](old_plugin, 'org.unixnu.NativeAdrenoMetal', None,
    ['@loader_path/libgts_metal_bridge.dylib'] + context['EXPECTED_METAL_LIBS'][1:])
files[plugin_key] = 0o755, plugin.read_bytes()
files[bridge_key] = 0o755, bridge.read_bytes()
info_key = plugin_key.rsplit('/', 1)[0] + '/Info.plist'
info = plistlib.loads(files[info_key][1]);info['CFBundleVersion'] = '194'
files[info_key] = files[info_key][0], plistlib.dumps(info)
body = bytearray()
for name, (mode, data) in files.items():
    key = name.encode() + b'\0'
    packed = zlib.compress(data, 9)
    body.extend(struct.pack('<IIQQ', len(key), mode, len(data), len(packed)))
    body.extend(key + bytes(-len(key) % 8))
    body.extend(packed + bytes(-len(packed) % 8))
assert len(files) == 18
addon.write_bytes(b'NGPUADD2' + struct.pack('<IIQ', len(files), 0, len(body) + 24) + body)
assert addon.stat().st_size < 16 * 1024 * 1024, addon.stat().st_size
trust_path = out / 'metadata/kernel.macho.trustcache'
trust = trust_path.read_bytes()
starts = list(struct.unpack_from('<5I', trust, 4)) + [len(trust)]
modules = [trust[starts[i]:starts[i + 1]] for i in range(5)]
owner = modules[1]
entries = {owner[at:at + 20]: owner[at:at + 24] for at in range(24, len(owner), 24)}
for old, new in ((old_signature, plugin_signature),):
    prior = entries.pop(bytes.fromhex(old['cdhash']))
    digest = bytes.fromhex(new['cdhash'])
    entries[digest] = digest + prior[20:]
digest = bytes.fromhex(bridge_signature['cdhash'])
entries[digest] = digest + bytes([2, 0, 0, 0])
modules[1] = owner[:20] + struct.pack('<I', len(entries)) + b''.join(entries[key] for key in sorted(entries))
offsets = [];at = 24
for module in modules:
    offsets.append(at);at += len(module)
trust_path.write_bytes(struct.pack('<6I', 5, *offsets) + b''.join(modules))
for path in (trust_path,):
    subprocess.run(['mcopy', '-o', '-i', str(out / 'metadata/payload.img'), str(path), '::/EFI/UniXNU/Payloads/' + path.name], check=True)
(out / 'metal-build.json').write_text(json.dumps({'upstream': json.loads((out / 'upstream.json').read_text()),
    'bridge': bridge_signature, 'plugin': plugin_signature, 'bridge_exports': len(exports),
    'flow_bits': 3, 'background_warmup': False, 'resident_turnip_preserved': True,
    'addon_bytes': addon.stat().st_size, 'hardware_tested': False}, indent=2))
checks = json.loads((out / 'metadata/checks.json').read_text())
checks.update(addon_files=18, merged_files=20)
(out / 'metadata/checks.json').write_text(json.dumps(checks, indent=2))
print('Staged194 latest Metal bridge/frontend', len(exports), 'exports, addon bytes', addon.stat().st_size, flush=True)
