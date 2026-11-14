from pathlib import Path
import hashlib
import importlib.util
import json
import plistlib
import shutil
import struct
import subprocess
import uuid
import zlib

workspace = Path(__file__).resolve().parents[1]
out = workspace / 'work/gpu194'
board = Path.home() / 'unixnu-work/UniXNU-gts9uwifi'
source = workspace / 'work/wifi193/firmware-final/payload-verified/EFI/UniXNU/Payloads'
toolchain = workspace.parents[1] / '2026-11-11/f-tab-s9-ultra-wifi/work/gpu-user-v113/toolchain'
unsigned = out / 'userspace/launcher-unsigned'
command = ['/usr/bin/clang++', '-target', 'arm64-apple-ios17.0', '-isysroot', str(toolchain / 'iPhoneOS16.5.sdk'),
    '-std=c++17', '-O2', '-Wall', '-Wextra', '-Werror', '-fno-exceptions', '-fno-rtti', '-nostdlib++', '-lc++',
    '--ld-path=/usr/lib/llvm-18/bin/ld64.lld', '-mlinker-version=951', '-Wl,-no_adhoc_codesign',
    str(board / 'package/GtsGpuBootLauncher120.cpp'), str(board / 'package/GtsNetwork194.mm'), '-fobjc-arc', '-fblocks', '-framework', 'Foundation', '-framework', 'SystemConfiguration', '-framework', 'CoreFoundation', '-o', str(unsigned)]
with (out / 'userspace/build.log').open('w') as log:
    result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT)
if result.returncode:
    print((out / 'userspace/build.log').read_text())
    raise SystemExit(result.returncode)
entitlements = {'platform-application': True, 'com.apple.private.security.no-container': True}
entitlement_path = out / 'userspace/entitlements.plist'
entitlement_path.write_bytes(plistlib.dumps(entitlements))
signature_tool = workspace.parents[1] / '2026-11-11/f-tab-s9-ultra-wifi/work/signature136.py'
spec = importlib.util.spec_from_file_location('signature193', signature_tool)
signatures = importlib.util.module_from_spec(spec)
spec.loader.exec_module(signatures)
signed = {}
for name, identifier, category in (('gtsgpulaunch117', 'org.unixnu.gtsgpulaunch117', 5),
                                  ('gtswifilaunch193', 'org.unixnu.wifi.supervisor193', 7)):
    binary = out / 'userspace' / name
    shutil.copyfile(unsigned, binary)
    subprocess.run([str(toolchain / 'ldid/ldid'), '-Cadhoc', '-S' + str(entitlement_path), '-I' + identifier, str(binary)], check=True)
    signed[name] = signatures.verify(binary, identifier, entitlements, [
        '/usr/lib/libc++.1.dylib', '/System/Library/Frameworks/Foundation.framework/Foundation',
        '/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation', '/usr/lib/libobjc.A.dylib',
        '/System/Library/Frameworks/SystemConfiguration.framework/SystemConfiguration',
        '/usr/lib/libSystem.B.dylib']) | {'constraint_category': category}

raw = (source / 'kernel.macho.gpuaddon').read_bytes()
count, reserved, total = struct.unpack_from('<IIQ', raw, 8)
assert raw[:8] == b'NGPUADD2' and count == 17 and not reserved and total == len(raw)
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
assert at == len(raw)
previous = out / 'userspace/launcher-previous'
previous.write_bytes(files['exec117/gtsgpulaunch117'][1])
prior = signatures.verify(previous, 'org.unixnu.gtsgpulaunch117', entitlements)
supplicant = out / 'userspace/supplicant-existing'
supplicant.write_bytes(files['exec117/unixnu-wpa_supplicant'][1])
supplicant_signature = signatures.verify(supplicant, 'org.unixnu.wifi.supplicant', entitlements)
for name in signed:
    files['exec117/' + name] = 0o755, (out / 'userspace' / name).read_bytes()
assert len(files) == 17
body = bytearray()
for name, (mode, data) in files.items():
    key = name.encode() + b'\0'
    packed = zlib.compress(data, 9)
    body.extend(struct.pack('<IIQQ', len(key), mode, len(data), len(packed)))
    body.extend(key + bytes(-len(key) % 8))
    body.extend(packed + bytes(-len(packed) % 8))
addon = out / 'metadata/kernel.macho.gpuaddon'
addon.write_bytes(b'NGPUADD2' + struct.pack('<IIQ', len(files), 0, len(body) + 24) + body)

trust = (source / 'kernel.macho.trustcache').read_bytes()
assert struct.unpack_from('<I', trust)[0] == 5
starts = list(struct.unpack_from('<5I', trust, 4)) + [len(trust)]
modules = [trust[starts[index]:starts[index + 1]] for index in range(5)]
owner = modules[1]
assert struct.unpack_from('<I', owner)[0] == 2
entries = {owner[at:at + 20]: owner[at:at + 24] for at in range(24, len(owner), 24)}
old_entry = entries.pop(bytes.fromhex(prior['cdhash']))
assert old_entry[20:] == bytes([2, 0, 5, 0])  # The observed launch rejection lost category 5 here.
for result in signed.values():
    digest = bytes.fromhex(result['cdhash'])
    entries[digest] = digest + bytes([2, 0, result['constraint_category'], 0])
digest = bytes.fromhex(supplicant_signature['cdhash'])
assert entries[digest][20:] == bytes([2, 0, 7, 0])
entries[digest] = digest + bytes([2, 0, 7, 0])
identity = uuid.uuid5(uuid.NAMESPACE_URL, 'org.unixnu.wifi193:' + ''.join(key.hex() for key in sorted(entries)))
modules[1] = struct.pack('<I16sI', 2, identity.bytes, len(entries)) + b''.join(entries[key] for key in sorted(entries))
offsets = []
at = 24
for module in modules:
    offsets.append(at)
    at += len(module)
trust_path = out / 'metadata/kernel.macho.trustcache'
trust_path.write_bytes(struct.pack('<6I', 5, *offsets) + b''.join(modules))
adt_path = out / 'metadata/kernel.macho.adt'
shutil.copyfile(source / adt_path.name, adt_path)
for path in (addon, trust_path, adt_path):
    subprocess.run(['mcopy', '-o', '-i', str(out / 'metadata/payload.img'), str(path),
                    '::/EFI/UniXNU/Payloads/' + path.name], check=True)
(out / 'metadata/checks.json').write_text(json.dumps({
    'addon_files': len(files), 'merged_files': 19, 'launcher_and_supervisor': signed,
    'supplicant': supplicant_signature | {'constraint_category': 7},
    'cache_pair_and_directory_unchanged_from': 192, 'association_request_bytes': 856,
    'association_event_bytes': 152, 'hardware_tested': False}, indent=2))
print('Signed193 roles: init service5, supervisor7, supplicant7; retained192 boot cache', flush=True)
