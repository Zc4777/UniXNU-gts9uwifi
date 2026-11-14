from pathlib import Path
import json
import plistlib
import struct
import zlib

workspace = Path(__file__).resolve().parents[1]
source = workspace / 'work/wifi188/firmware-final/payload-verified/EFI/UniXNU/Payloads'
out = workspace / 'work/wifi189/metadata'
raw = (source / 'kernel.macho.gpuaddon').read_bytes()
count = struct.unpack_from('<I', raw, 8)[0]
at = 24
print('addon files', count)
for _ in range(count):
    length, mode, size, packed = struct.unpack_from('<IIQQ', raw, at)
    at += 24
    name = raw[at:at + length - 1].decode()
    at += (length + 7) & ~7
    data = zlib.decompress(raw[at:at + packed])
    at += (packed + 7) & ~7
    print(name, len(data))
    if name == 'launch-cache117/launchd.plist':
        (out / 'original-launchd.plist').write_bytes(data)
        cache = plistlib.loads(data)
        for key, job in cache['LaunchDaemons'].items():
            if any(token in key.lower() for token in ('wifid', 'configd', 'networkd', 'wpa')):
                print(json.dumps({key: job}, default=str)[:2600])
