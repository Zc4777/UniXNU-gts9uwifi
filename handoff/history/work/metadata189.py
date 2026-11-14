from pathlib import Path
import hashlib
import importlib.util
import json
import plistlib
import struct
import subprocess
import uuid
import zlib

workspace = Path(__file__).resolve().parents[1]
out = workspace / 'work/wifi189/metadata'
source = workspace / 'work/wifi188/firmware-final/payload-verified/EFI/UniXNU/Payloads'
binary = workspace / 'work/wifi189/userspace/unixnu-wpa_supplicant'
signature_tool = workspace.parents[1] / '2026-11-11/f-tab-s9-ultra-wifi/work/signature136.py'
spec = importlib.util.spec_from_file_location('wifi189_signature', signature_tool)
signatures = importlib.util.module_from_spec(spec)
spec.loader.exec_module(signatures)
signed = signatures.verify(binary, 'org.unixnu.wifi.supplicant',
                           {'platform-application': True, 'com.apple.private.security.no-container': True})

raw = (source / 'kernel.macho.gpuaddon').read_bytes()
assert raw[:8] == b'NGPUADD2'
count, reserved, total = struct.unpack_from('<IIQ', raw, 8)
assert count == 14 and not reserved and total == len(raw)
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
    files[name] = (mode, data)
assert at == len(raw)

cache_name = 'launch-cache117/launchd.plist'
cache = plistlib.loads(files[cache_name][1])
job = {'Label': 'org.unixnu.wifi.supplicant', 'ProgramArguments': [
    '/usr/libexec/unixnu-wpa_supplicant', '-Dsheng', '-ien0',
    '-c/private/var/ngpu/etc/wifi/wpa_supplicant.conf', '-q', '-s'],
    'RunAtLoad': True, 'KeepAlive': True, 'ThrottleInterval': 3,
    'UserName': 'root', 'Umask': 0o77, 'ProcessType': 'Interactive'}
job_path = '/System/Library/LaunchDaemons/org.unixnu.wifi.supplicant.plist'
assert job_path not in cache['LaunchDaemons']
cache['LaunchDaemons'][job_path] = job
data = plistlib.dumps(cache, fmt=plistlib.FMT_BINARY, sort_keys=False)

# Same detached SHA256/4K CodeDirectory format as the current boot cache.
requirements = struct.pack('>III', 0xfade0c01, 12, 0)
identifier = b'org.unixnu.wifi189.launch-cache\0'
pages = (len(data) + 4095) // 4096
hash_offset = 88 + len(identifier) + 64
cd_length = hash_offset + pages * 32
cd = struct.pack('>9I4B4I4Q', 0xfade0c02, cd_length, 0x20400, 2, hash_offset,
                 88, 2, pages, len(data), 32, 2, 0, 12, 0, 0, 0, 0, 0, 0, 0, 0)
cd += identifier + hashlib.sha256(requirements).digest() + bytes(32)
cd += b''.join(hashlib.sha256(data[off:off + 4096]).digest() for off in range(0, len(data), 4096))
assert len(cd) == cd_length
signature = struct.pack('>7I', 0xfade0cc0, 28 + cd_length + 12, 2, 0, 28, 2, 28 + cd_length) + cd + requirements
files[cache_name] = (files[cache_name][0], data)
files[cache_name + '.sig'] = (files[cache_name + '.sig'][0], signature)
files['exec117/unixnu-wpa_supplicant'] = (0o755, binary.read_bytes())
files['etc/wifi/wpa_supplicant.conf'] = (0o600, b'# Networks are supplied by the native Wi-Fi control channel.\nap_scan=1\n')
assert len(files) == 16

body = bytearray()
for name, (mode, data) in files.items():
    key = name.encode() + b'\0'
    packed = zlib.compress(data, 9)
    body.extend(struct.pack('<IIQQ', len(key), mode, len(data), len(packed)))
    body.extend(key + bytes(-len(key) % 8))
    body.extend(packed + bytes(-len(packed) % 8))
addon = out / 'kernel.macho.gpuaddon'
addon.write_bytes(b'NGPUADD2' + struct.pack('<IIQ', len(files), 0, 24 + len(body)) + body)

trust = (source / 'kernel.macho.trustcache').read_bytes()
module_count = struct.unpack_from('<I', trust)[0]
assert module_count == 5
starts = list(struct.unpack_from('<5I', trust, 4)) + [len(trust)]
modules = [trust[starts[i]:starts[i + 1]] for i in range(5)]
owner = modules[1]
assert struct.unpack_from('<I', owner)[0] == 2
entries = {owner[at:at + 20]: owner[at:at + 24] for at in range(24, len(owner), 24)}
for digest in (bytes.fromhex(signed['cdhash']), hashlib.sha256(cd).digest()[:20]):
    entries[digest] = digest + bytes([2, 0, 0, 0])
identity = uuid.uuid5(uuid.NAMESPACE_URL, 'org.unixnu.wifi189:' + ''.join(key.hex() for key in sorted(entries)))
modules[1] = struct.pack('<I16sI', 2, identity.bytes, len(entries)) + b''.join(entries[key] for key in sorted(entries))
offsets = []
at = 24
for module in modules:
    offsets.append(at)
    at += len(module)
trust_path = out / 'kernel.macho.trustcache'
trust_path.write_bytes(struct.pack('<6I', 5, *offsets) + b''.join(modules))

# Preserve the selected hardware ADT and add the real WLAN device's name.
# Stock wifid has _LimitLoadToDeviceTree = [wlan, marconi-wifi].
adt = (source / 'kernel.macho.adt').read_bytes()


def read_node(offset):
    properties, children = struct.unpack_from('<II', adt, offset)
    offset += 8
    values = []
    for _ in range(properties):
        key, length = struct.unpack_from('<32sI', adt, offset)
        size = length & 0x7fffffff
        value = adt[offset + 36:offset + 36 + ((size + 3) & ~3)]
        values.append((key, length, value))
        offset += 36 + len(value)
    nodes = []
    for _ in range(children):
        child, offset = read_node(offset)
        nodes.append(child)
    return (values, nodes), offset


def node_name(node):
    return next(value.split(b'\0', 1)[0] for key, _, value in node[0] if key.rstrip(b'\0') == b'name')


def encode_node(node):
    properties, children = node
    return struct.pack('<II', len(properties), len(children)) + b''.join(
        struct.pack('<32sI', key, length) + value for key, length, value in properties) + b''.join(map(encode_node, children))


tree, end = read_node(0)
assert end == len(adt) and encode_node(tree) == adt
arm_io = next(child for child in tree[1] if node_name(child) == b'arm-io')
assert not any(node_name(child) == b'wlan' for child in arm_io[1])
properties = []
for key, value in ((b'name', b'wlan\0'), (b'compatible', b'qcom,wcn7850\0'),
                   (b'device_type', b'network\0'), (b'status', b'okay\0')):
    properties.append((key.ljust(32, b'\0'), len(value), value + bytes(-len(value) % 4)))
arm_io[1].append((properties, []))
adt_path = out / 'kernel.macho.adt'
adt_path.write_bytes(encode_node(tree))

for path in (addon, trust_path, adt_path):
    subprocess.run(['mcopy', '-o', '-i', str(out / 'payload.img'), str(path),
                    '::/EFI/UniXNU/Payloads/' + path.name], check=True)
(out / 'checks.json').write_text(json.dumps({'addon_files': len(files), 'supplicant': signed,
    'launchd_job': job, 'owner_entries': len(entries), 'wlan_device_tree': True,
    'hardware_tested': False}, indent=2))
print('Staged Wi-Fi en0 service, signed supplicant, launchd cache and WLAN device tree', flush=True)
