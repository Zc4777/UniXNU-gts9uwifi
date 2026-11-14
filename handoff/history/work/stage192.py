from pathlib import Path
import difflib
import hashlib
import json
import shutil
import struct
import subprocess
import zlib

workspace = Path(__file__).resolve().parents[1]
previous = workspace / 'work/wifi191'
out = workspace / 'work/wifi192'
root = Path.home() / 'unixnu-work'
board = root / 'UniXNU-gts9uwifi'
for name in ('kernel', 'metadata', 'sources'):
    (out / name).mkdir(parents=True, exist_ok=True)
for name in ('payload.img', 'unixnu.toml'):
    shutil.copyfile(previous / 'metadata' / name, out / 'metadata' / name)
shutil.copyfile(previous / 'firmware.json', out / 'firmware.json')


def unpack(path):
    raw = path.read_bytes()
    count, reserved, total = struct.unpack_from('<IIQ', raw, 8)
    assert raw[:8] == b'NGPUADD2' and not reserved and total == len(raw)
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
    return files


payload = 'firmware-final/payload-verified/EFI/UniXNU/Payloads'
files = unpack(previous / payload / 'kernel.macho.gpuaddon')
known = unpack(workspace / 'work/wifi188' / payload / 'kernel.macho.gpuaddon')
cache = 'launch-cache117/launchd.plist'
assert files[cache] == known[cache]
# Reuse the exact cache/signature pair observed booting on this tablet. A new
# owner Data directory gives this generation fresh vnodes instead of rewriting
# a differently sized, previously signed cache in place across AP upgrades.
for name in (cache, cache + '.sig'):
    files[name] = known[name]
files = {name.replace('launch-cache117/', 'launch-cache192/'): value for name, value in files.items()}
assert len(files) == 16
body = bytearray()
for name, (mode, data) in files.items():
    key = name.encode() + b'\0'
    packed = zlib.compress(data, 9)
    body.extend(struct.pack('<IIQQ', len(key), mode, len(data), len(packed)))
    body.extend(key + bytes(-len(key) % 8))
    body.extend(packed + bytes(-len(packed) % 8))
addon = out / 'metadata/kernel.macho.gpuaddon'
addon.write_bytes(b'NGPUADD2' + struct.pack('<IIQ', len(files), 0, len(body) + 24) + body)
trust = (previous / payload / 'kernel.macho.trustcache').read_bytes()
signature = known[cache + '.sig'][1]
cd_offset = struct.unpack_from('>I', signature, 16)[0]
cd_size = struct.unpack_from('>I', signature, cd_offset + 4)[0]
cache_hash = hashlib.sha256(signature[cd_offset:cd_offset + cd_size]).digest()[:20]
starts = list(struct.unpack_from('<5I', trust, 4)) + [len(trust)]
owner = trust[starts[1]:starts[2]]
assert cache_hash in [owner[at:at + 20] for at in range(24, len(owner), 24)]
for name, data in (('kernel.macho.trustcache', trust),
                   ('kernel.macho.adt', (previous / payload / 'kernel.macho.adt').read_bytes())):
    (out / 'metadata' / name).write_bytes(data)
for path in (addon, out / 'metadata/kernel.macho.trustcache', out / 'metadata/kernel.macho.adt'):
    subprocess.run(['mcopy', '-o', '-i', str(out / 'metadata/payload.img'), str(path),
                    '::/EFI/UniXNU/Payloads/' + path.name], check=True)

xnu = root / 'UniXNU/out/gts9uwifi/ipados-17.7.11-21H461/gts9uwifi/tree/.cache/xnu-work/bsd/kern/kern_exec.c'
baseline = out / 'sources/kern_exec.baseline.c'
if not baseline.exists():
    shutil.copyfile(xnu, baseline)
original = baseline.read_text()
assert original.count('"/private/var/ngpu/launch-cache117"') == 2
updated = original.replace('"/private/var/ngpu/launch-cache117"', '"/private/var/ngpu/launch-cache192"')
old = '''		if (equal) {
			return -1;
		}'''
new = '''		if (equal) {
			if (!strncmp(path, "/private/var/ngpu/launch-cache192/", sizeof("/private/var/ngpu/launch-cache192/") - 1)) {
				printf("GTSBOOTCACHE192 path=%s bytes=%llu exact=1 reused=1\\n", path, (unsigned long long)size);
			}
			return -1;
		}'''
assert updated.count(old) == 1
updated = updated.replace(old, new)
old = '''	int close_error = vnode_close(vp, FWRITE, ctx);
	return error ? error : close_error;
}'''
new = '''	if (!error && !strncmp(path, "/private/var/ngpu/launch-cache192/", sizeof("/private/var/ngpu/launch-cache192/") - 1)) {
		const int exact = native_gpu_addon_equal(vp, data, size, mode, ctx);
		printf("GTSBOOTCACHE192 path=%s bytes=%llu exact=%d reused=0\\n", path, (unsigned long long)size, exact);
		if (!exact) error = EIO;
	}
	int close_error = vnode_close(vp, FWRITE, ctx);
	return error ? error : close_error;
}'''
assert updated.count(old) == 1
updated = updated.replace(old, new)
patch_name = 'zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz-wifi192-cache-generation.patch'
(board / 'patches/xnu' / patch_name).write_text(''.join(difflib.unified_diff(
    original.splitlines(True), updated.splitlines(True), fromfile='a/bsd/kern/kern_exec.c', tofile='b/bsd/kern/kern_exec.c')))
series = board / 'patches/xnu/series'
entries = series.read_text()
if patch_name not in entries:
    series.write_text(entries.rstrip() + '\n' + patch_name + '\n')
(out / 'sources/kern_exec.c').write_text(updated)
(out / 'metadata/checks.json').write_text(json.dumps({
    'cache_directory': '/private/var/ngpu/launch-cache192',
    'cache_signature_pair_from': 188, 'cache_cdhash': cache_hash.hex(),
    'cache_sha256': hashlib.sha256(known[cache][1]).hexdigest(),
    'addon_files': len(files), 'runtime_cache_readback': True, 'hardware_tested': False}, indent=2))
print('Staged192 fresh cache generation, exact observed v188 signature pair, retained191 MAC/supervisor', flush=True)
