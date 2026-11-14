"""Remove native Mach-O STABS while preserving all non-debug symbols and VAs."""
from pathlib import Path
import hashlib, json, struct, subprocess

workspace = Path(__file__).resolve().parents[1]
out = workspace / 'work/wifi188/kernel'
uni = Path.home() / 'unixnu-work/UniXNU'
tree = uni / 'out/gts9uwifi/ipados-17.7.11-21H461/gts9uwifi/tree'
native = tree / 'build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/mach.development.bcm2837.unstripped.noctf'
data = native.read_bytes()
commands = {}
offset = 32
for _ in range(struct.unpack_from('<I', data, 16)[0]):
    command, size = struct.unpack_from('<II', data, offset)
    if command == 0x19 and data[offset + 8:offset + 24].rstrip(b'\0') == b'__LINKEDIT':
        commands['linkedit'] = offset
    elif command != 0x19:
        assert command not in commands
        commands[command] = offset
    offset += size
assert set(commands) == {'linkedit', 2, 11, 0x1b, 0x32, 0x2a, 5, 0x26}, commands
symtab, dysymtab, linkedit = (commands[k] for k in (2, 11, 'linkedit'))
symoff, nsyms, stroff, strsize = struct.unpack_from('<4I', data, symtab + 8)
local, nlocal, ext, nextdef, undef, nundef, *extra = struct.unpack_from('<18I', data, dysymtab + 8)
assert (local, ext, undef, nundef) == (0, nlocal, nsyms, 0)
assert not any(extra[:10]), extra  # No index-bearing indirect or external relocation tables.
assert stroff == symoff + 16 * nsyms and stroff + strsize == len(data)
assert struct.unpack_from('<Q', data, linkedit + 40)[0] < symoff
strings = bytearray(b'\0')
string_index = {b'': 0}
symbols = bytearray()
kept_local = kept_ext = 0
for i in range(nsyms):
    at = symoff + i * 16
    name, typ = struct.unpack_from('<IB', data, at)
    if typ & 0xe0:
        assert i < nlocal
        continue
    assert name < strsize
    key = data[stroff + name:data.index(0, stroff + name)]
    if key not in string_index:
        string_index[key] = len(strings)
        strings.extend(key + b'\0')
    symbols.extend(struct.pack('<I', string_index[key]) + data[at + 4:at + 16])
    kept_local += i < nlocal
    kept_ext += i >= nlocal
assert kept_ext == nextdef
result = bytearray(data[:symoff]) + symbols + strings
struct.pack_into('<4I', result, symtab + 8, symoff, kept_local + kept_ext, symoff + len(symbols), len(strings))
struct.pack_into('<6I', result, dysymtab + 8, 0, kept_local, kept_local, kept_ext, kept_local + kept_ext, 0)
struct.pack_into('<Q', result, linkedit + 48, len(result) - struct.unpack_from('<Q', data, linkedit + 40)[0])
compact = out / 'native-no-stabs.macho'
compact.write_bytes(result)
original = uni / 'out/gts9uwifi/ipados-17.7.11-21H461/gts9uwifi/kernel'
prior_report = json.loads((original / 'kernel.json').read_text())
with (workspace / 'work/wifi188/kernel/build.log').open() as log:
    line = next(l for l in log if l.startswith('+ python3 ') and 'emit_prelink.py' in l)
import shlex
args = shlex.split(line[2:])
args[args.index('--kernel') + 1] = str(compact)
args[args.index('--output') + 1] = str(out / 'kernel.original.macho')
subprocess.run(args, cwd=tree, check=True)
report = json.loads((out / 'kernel.original.json').read_text())
assert report['original_executable_sha256'] == prior_report['original_executable_sha256']
(out / 'compaction.json').write_text(json.dumps(dict(native_before=len(data), native_after=len(result), removed_stabs=nsyms-kept_local-kept_ext, retained_symbols=kept_local+kept_ext, original_executable_sha256=report['original_executable_sha256']), indent=2))
print('Removed STABS bytes', len(data) - len(result), flush=True)



