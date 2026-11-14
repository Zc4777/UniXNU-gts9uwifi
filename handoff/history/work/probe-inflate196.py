from pathlib import Path
import hashlib
import json
import struct
import zlib

workspace = Path(__file__).resolve().parents[1]
out = workspace / 'work/gpu196'
out.mkdir(parents=True, exist_ok=True)
old = workspace.parents[1] / '2026-11-11/f-tab-s9-ultra-wifi'
setup = (old / 'work/test-clock112-arm64.py').read_text().split('state={};writes=[];reads=[]', 1)[0]
setup = setup.replace("B=Path(__file__).resolve().parent.parent;R=B/'work/gpu-process-render-v112'",
    "B=Path(" + repr(str(old)) + ");R=Path(" + repr(str(workspace / 'work/gpu195')) + ")")
setup = setup.replace("native=T/'build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/mach.development.bcm2837.unstripped.noctf'",
    "native=R/'kernel/native-no-stabs.macho'")
exec(compile(setup, 'real-kernel-zlib196', 'exec'))
addon = (workspace / 'work/gpu195/metadata/kernel.macho.gpuaddon').read_bytes()
at = 24
for _ in range(struct.unpack_from('<I', addon, 8)[0]):
    length, mode, size, packed = struct.unpack_from('<IIQQ', addon, at)
    at += 24
    name = addon[at:at + length - 1].decode()
    at += (length + 7) & ~7
    if name.endswith('libgts_metal_bridge194.dylib'):
        compressed = addon[at:at + packed]
        expected = zlib.decompress(compressed)
        assert len(expected) == size
        break
    at += (packed + 7) & ~7
else:
    raise AssertionError('missing exact failing stream')
emu.mem_map(0x200000, 0x8000000)
source, destination, stream_address = 0x200000, 0x2000000, 0x130000
emu.mem_write(source, compressed)
arena = 0x5000000


def allocate(*_):
    global arena
    count = emu.reg_read(UC_ARM64_REG_X1)
    size = emu.reg_read(UC_ARM64_REG_X2)
    address = arena
    arena += (count * size + 4095) & ~4095
    assert arena < 0x8000000
    ret(address)


def memcopy(*_):
    target, origin, length = [emu.reg_read(UC_ARM64_REG_X0 + i) for i in range(3)]
    emu.mem_write(target, bytes(emu.mem_read(origin, length)))
    ret(target)


def memset(*_):
    target, value, length = [emu.reg_read(UC_ARM64_REG_X0 + i) for i in range(3)]
    emu.mem_write(target, bytes([value & 255]) * length)
    ret(target)


for name, function in (('_native_gpu_addon_zalloc', allocate), ('_native_gpu_addon_zfree', lambda *_: ret()),
                       ('_memcpy', memcopy), ('_memmove', memcopy), ('_memset', memset)):
    assert name in symbols, name
    emu.hook_add(UC_HOOK_CODE, function, begin=sym(name), end=sym(name))


def execute(name, arguments):
    emu.reg_write(UC_ARM64_REG_SP, 0xffffffe5000ff000)
    emu.reg_write(UC_ARM64_REG_LR, 0x100000)
    for index, value in enumerate(arguments):
        emu.reg_write(UC_ARM64_REG_X0 + index, value)
    emu.emu_start(sym(name), 0x100000, count=1500000000)
    assert emu.reg_read(UC_ARM64_REG_PC) == 0x100000, 'instruction bound in ' + name
    value = emu.reg_read(UC_ARM64_REG_X0) & 0xffffffff
    return value - 0x100000000 if value & 0x80000000 else value


results = []
for name in ('_native_gpu_addon_inflate', '_native_gpu_addon_install', '_inflateInit2_', '_inflate', '_inflateEnd'):
    print('symbol', name, hex(symbols[name]) if name in symbols else 'inlined', flush=True)
start = symbols['_native_gpu_addon_install']
reverse = {value: name for name, value in symbols.items()}
for delta in range(0, 4096, 4):
    pc = start + delta
    word = struct.unpack('<I', emu.mem_read(pc, 4))[0]
    if word & 0xfc000000 != 0x94000000: continue
    immediate = word & 0x3ffffff
    if immediate & (1 << 25): immediate -= 1 << 26
    target = pc + immediate * 4
    if 'inflate' in reverse.get(target, ''):
        print('actual installer call', hex(pc), hex(target), reverse[target], flush=True)
for chunk in (0, 65536):
    arena = 0x5000000
    emu.mem_write(stream_address, bytes(112))
    emu.mem_write(stream_address + 64, struct.pack('<QQ', sym('_native_gpu_addon_zalloc'), sym('_native_gpu_addon_zfree')))
    emu.mem_write(0x131000, b'1.2.3\0')
    assert execute('_inflateInit2_', [stream_address, 15, 0x131000, 112]) == 0
    previous_in = previous_out = 0
    calls = 0
    while True:
        length_in = min(chunk or len(compressed), len(compressed) - previous_in)
        length_out = min(chunk or len(expected), len(expected) - previous_out)
        emu.mem_write(stream_address, struct.pack('<QI', source + previous_in, length_in))
        emu.mem_write(stream_address + 24, struct.pack('<QI', destination + previous_out, length_out))
        result = execute('_inflate', [stream_address, 0 if chunk else 4])
        calls += 1
        total_in = struct.unpack('<Q', emu.mem_read(stream_address + 16, 8))[0]
        total_out = struct.unpack('<Q', emu.mem_read(stream_address + 40, 8))[0]
        if result != 0 or (total_in == previous_in and total_out == previous_out):
            break
        previous_in, previous_out = total_in, total_out
    pointer = struct.unpack('<Q', emu.mem_read(stream_address + 48, 8))[0]
    message = bytes(emu.mem_read(pointer, 100)).split(b'\0', 1)[0].decode() if pointer else ''
    actual = bytes(emu.mem_read(destination, total_out))
    row = dict(chunk=chunk, result=result, total_in=total_in, total_out=total_out, message=message,
               calls=calls, exact=actual == expected, expected_sha256=hashlib.sha256(expected).hexdigest())
    print(json.dumps(row), flush=True)
    results.append(row)
    execute('_inflateEnd', [stream_address])
(out / 'real-kernel-inflate.json').write_text(json.dumps({'real_kernel_zlib': True,
    'kernel_sha256': hashlib.sha256(raw).hexdigest(), 'packed_bytes': len(compressed), 'cases': results}, indent=2))

files = []
at = 24
for _ in range(struct.unpack_from('<I', addon, 8)[0]):
    length, mode, size, packed = struct.unpack_from('<IIQQ', addon, at)
    at += 24
    name = addon[at:at + length - 1].decode()
    at += (length + 7) & ~7
    body = zlib.decompress(addon[at:at + packed])
    at += (packed + 7) & ~7
    files.append((name, mode, body))
emu.mem_write(source, addon)
file_heap = 0x2000000
arena = 0x5000000
allocations = writes = 0


def available(*_):
    pointer, length = [emu.reg_read(UC_ARM64_REG_X0 + i) for i in range(2)]
    emu.mem_write(pointer, struct.pack('<Q', source))
    emu.mem_write(length, struct.pack('<Q', len(addon)))
    ret(1)


def file_allocate(*_):
    global allocations, file_heap
    assert allocations < len(files), allocations
    size = len(files[allocations][2])
    address = file_heap
    file_heap += (size + 4095) & ~4095
    assert file_heap < 0x5000000
    allocations += 1
    ret(address)


def write_file(*_):
    global writes
    path, data, size, mode = [emu.reg_read(UC_ARM64_REG_X0 + i) for i in range(4)]
    name = bytes(emu.mem_read(path, 192)).split(b'\0', 1)[0].decode()
    expected_name, expected_mode, body = files[writes]
    assert name == '/private/var/ngpu/' + expected_name, (name, expected_name)
    assert mode == expected_mode and size == len(body)
    assert bytes(emu.mem_read(data, size)) == body, name
    print('actual installer wrote', name, size, flush=True)
    writes += 1
    ret(0)


def format_path(*_):
    dest, capacity, format_pointer = [emu.reg_read(UC_ARM64_REG_X0 + i) for i in range(3)]
    name_pointer = struct.unpack('<Q', emu.mem_read(emu.reg_read(UC_ARM64_REG_SP), 8))[0]
    name = bytes(emu.mem_read(name_pointer, 160)).split(b'\0', 1)[0]
    text = b'/private/var/ngpu/' + name
    assert len(text) < capacity
    emu.mem_write(dest, text + b'\0')
    ret(len(text))


for name, function in (('_native_ram_block_gpu_addon', available), ('_gts_userdata_gpu169', lambda *_: ret(0)),
    ('_vfs_context_current', lambda *_: ret(0x123000)), ('_native_gpu_addon_write', write_file),
    ('_native_gpu_addon_parents', lambda *_: ret(0)), ('_snprintf', format_path), ('_printf', lambda *_: ret())):
    assert name in symbols, name
    emu.hook_add(UC_HOOK_CODE, function, begin=sym(name), end=sym(name))
for name in symbols:
    if name.startswith('_kalloc') and 'Type' not in name:
        emu.hook_add(UC_HOOK_CODE, file_allocate, begin=sym(name), end=sym(name))
    if name.startswith('_kfree'):
        emu.hook_add(UC_HOOK_CODE, lambda *_: ret(), begin=sym(name), end=sym(name))
execute('_native_gpu_addon_install', [1, 0x130000])
counters = {name: struct.unpack('<i', emu.mem_read(sym('_native_gpu_addon_' + name), 4))[0]
    for name in ('files', 'written', 'same', 'failed', 'error')}
print('actual installer counters', json.dumps(counters), 'allocations', allocations, 'writes', writes, flush=True)
assert writes == len(files) and not counters['failed'] and not counters['error']
