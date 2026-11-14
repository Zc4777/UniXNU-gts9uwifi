from pathlib import Path
import hashlib, json, re, shutil, zlib

workspace = Path(__file__).resolve().parents[1]
previous = workspace / 'work/wifi178'
out = workspace / 'work/wifi179'
board = Path.home() / 'unixnu-work/UniXNU-gts9uwifi'
package = board / 'package'
for name in ('kernel', 'metadata', 'sources'):
    (out / name).mkdir(parents=True, exist_ok=True)
for name in ('payload.img', 'checks.json'):
    shutil.copyfile(previous / 'metadata' / name, out / 'metadata' / name)

manifest = json.loads((previous / 'firmware/manifest.json').read_text())
assembly = (previous / 'sources/GtsWifiFirmware178.S').read_text()
header = (previous / 'sources/GtsWifiManifest178.h').read_text()
header = header.replace('size_t bytes;', 'size_t bytes, packedBytes;')
for name, tag in [('amss.bin', 'amss'), ('m3.bin', 'm3'), ('board-2.bin', 'board2'), ('board.bin', 'board')]:
    entry = manifest['files'][name]
    original = package / f'GtsWifiFw178-{tag}.bin'
    raw = original.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == entry['sha256']
    packed = zlib.compress(raw, level=9)
    assert zlib.decompress(packed) == raw
    compressed = original.with_suffix('.zlib')
    compressed.write_bytes(packed)
    assembly = assembly.replace(original.name, compressed.name)
    header, count = re.subn(r'("' + re.escape(name) + r'",[^\n]+?,' + str(len(raw)) + r'),\{', lambda m: m[1] + ',' + str(len(packed)) + ',{', header)
    assert count == 1, name
    entry.update(packed_bytes=len(packed), packed_sha256=hashlib.sha256(packed).hexdigest())

source = (previous / 'sources/GtsWifiFirmware178.cpp').read_text()
source = source.replace('#include <IOKit/IOLib.h>', '#include <IOKit/IOLib.h>\n#include <libkern/zlib.h>')
source = source.replace('size_t(f.end-f.begin)!=f.bytes', 'uintptr_t(f.end)-uintptr_t(f.begin)!=f.packedBytes')
source = source.replace('memcpy(owned[i],f.begin,f.bytes);uint8_t digest[32];', '''uLongf decodedBytes = f.bytes;
  int result = uncompress(owned[i], &decodedBytes, f.begin, f.packedBytes);
  if (result != Z_OK || decodedBytes != f.bytes) {
   kprintf("GTSWIFI179 inflate-failed file=%s status=%d bytes=%llu\\n", f.name, result, (uint64_t)decodedBytes);
   return -5;
  }
  uint8_t digest[32];''')
assert 'uncompress(' in source
for name, data in [('GtsWifiFirmware178.S', assembly), ('GtsWifiManifest178.h', header), ('GtsWifiFirmware178.cpp', source)]:
    (package / name).write_text(data)
    (out / 'sources' / name).write_text(data)
(out / 'firmware.json').write_text(json.dumps(manifest, indent=2))
print('Compressed firmware bytes', sum(entry['packed_bytes'] for entry in manifest['files'].values()))
