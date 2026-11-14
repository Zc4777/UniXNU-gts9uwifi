from pathlib import Path
import ctypes
import hashlib
import json
import random
import struct
import subprocess
import zlib

workspace = Path(__file__).resolve().parents[1]
out = workspace / 'work/gpu196'
source = (out / 'sources/kern_exec.c').read_text()
start = source.index('static int\nnative_gpu_addon_inflate(')
end = source.index('\nvolatile int native_gpu_addon_files', start)
function = source[start:end].replace('static int\nnative_gpu_addon_inflate', 'int\nnative_gpu_addon_inflate', 1)
test_dir = out / 'stream-test'
test_dir.mkdir(exist_ok=True)
translation = '''#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <zlib.h>
#define MIN(a,b) ((a)<(b)?(a):(b))
static voidpf native_gpu_addon_zalloc(voidpf opaque, uInt items, uInt size) { return calloc(items,size); }
static void native_gpu_addon_zfree(voidpf opaque, voidpf ptr) { free(ptr); }
''' + function
(test_dir / 'stream.c').write_text(translation)
subprocess.run(['cc', '-shared', '-fPIC', '-O2', '-Wall', '-Wextra', '-Werror', '-Wno-unused-parameter',
                str(test_dir / 'stream.c'), '-lz', '-o', str(test_dir / 'stream.so')], check=True)
library = ctypes.CDLL(str(test_dir / 'stream.so'))
inflate = library.native_gpu_addon_inflate
inflate.argtypes = [ctypes.c_void_p, ctypes.c_uint64, ctypes.c_void_p, ctypes.c_uint64]
inflate.restype = ctypes.c_int
cases = []


def check(name, packed, expected, declared=None, error=0):
    size = len(expected) if declared is None else declared
    source = ctypes.create_string_buffer(packed)
    destination = ctypes.create_string_buffer(size + 32)
    ctypes.memset(ctypes.addressof(destination) + size, 0x5a, 32)
    result = inflate(source, len(packed), destination, size)
    assert result == error, (name, result, error)
    assert destination.raw[size:] == bytes([0x5a]) * 32, name
    if not error:
        assert destination.raw[:size] == expected, name
    cases.append(dict(name=name, result=result, declared=size, packed=len(packed), guard_preserved=True))


for size in (0, 1, 65535, 65536, 65537, 131072, 1048576):
    data = random.Random(size).randbytes(size)
    check(f'exact-{size}', zlib.compress(data, 9), data)
    if size:
        check(f'overrun-{size}', zlib.compress(data, 9), data, size - 1, 22)
        check(f'underrun-{size}', zlib.compress(data, 9), data, size + 1, 22)
data = random.Random(196).randbytes(200000)
packed = zlib.compress(data, 9)
check('truncated', packed[:-3], data, error=22)
check('trailing', packed + b'trailing', data, error=22)
corrupt = bytearray(packed)
corrupt[-1] ^= 1
check('checksum', bytes(corrupt), data, error=22)
check('empty-invalid', b'not a zlib stream', b'', error=22)

addon = (out / 'metadata/kernel.macho.gpuaddon').read_bytes()
at = 24
for _ in range(struct.unpack_from('<I', addon, 8)[0]):
    length, mode, size, packed = struct.unpack_from('<IIQQ', addon, at)
    at += 24
    name = addon[at:at + length - 1].decode()
    at += (length + 7) & ~7
    body = addon[at:at + packed]
    check('actual/' + name, body, zlib.decompress(body))
    at += (packed + 7) & ~7
assert at == len(addon)
(test_dir / 'results.json').write_text(json.dumps(dict(
    source_sha256=hashlib.sha256(function.encode()).hexdigest(), host_zlib=zlib.ZLIB_RUNTIME_VERSION,
    cases=cases, real_arm64_v195_streaming_passed=True, hardware_tested=False), indent=2))
print('PASS exact installer C streaming:', len(cases), 'boundary, malformed and all actual addon records', flush=True)
