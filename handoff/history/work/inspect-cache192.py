from pathlib import Path
import hashlib
import json
import plistlib
import struct
import zlib

workspace = Path(__file__).resolve().parents[1]
cache_files = {}
for version in (188, 189, 190, 191):
    source = workspace / f'work/wifi{version}/firmware-final/payload-verified/EFI/UniXNU/Payloads/kernel.macho.gpuaddon'
    data = source.read_bytes()
    count = struct.unpack_from('<I', data, 8)[0]
    at = 24
    for _ in range(count):
        size, _, _, packed = struct.unpack_from('<IIQQ', data, at)
        at += 24
        name = data[at:at + size - 1].decode()
        at += (size + 7) & ~7
        body = zlib.decompress(data[at:at + packed])
        at += (packed + 7) & ~7
        if name == 'launch-cache117/launchd.plist':
            cache_files[version] = body
            cache = plistlib.loads(body)
            print(version, len(body), hashlib.sha256(body).hexdigest(),
                  {key: len(value) if isinstance(value, (dict, list)) else value for key, value in cache.items()})
            print('footer', body[-32:].hex())
            print('loads/dumps same', plistlib.dumps(cache, fmt=plistlib.FMT_BINARY, sort_keys=False) == body)
left = plistlib.loads(cache_files[188])
right = plistlib.loads(cache_files[191])
print('188/191 parsed equal', left == right)
for key in left:
    if left[key] != right.get(key):
        print('different key', key)
