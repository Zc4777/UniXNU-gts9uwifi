from pathlib import Path
import ctypes
import hashlib
import json
import re
import shutil
import subprocess

workspace = Path(__file__).resolve().parents[1]
previous = workspace / 'work/wifi183'
out = workspace / 'work/wifi184'
package = Path.home() / 'unixnu-work/UniXNU-gts9uwifi/package'
for name in ('kernel', 'metadata', 'sources'):
    (out / name).mkdir(parents=True, exist_ok=True)
for name in ('payload.img', 'checks.json'):
    shutil.copyfile(previous / 'metadata' / name, out / 'metadata' / name)


def replace(source, old, new):
    assert source.count(old) == 1, old
    return source.replace(old, new)


probe = (previous / 'sources/WifiProbe.cpp').read_text()
probe = replace(probe, 'extern "C" int gts_wifi_prepare182(void);\n#include "GtsWifiFirmware178.h"\n', '')
probe = replace(probe, 'WifiFull = 1, WifiFirmwareOnly, WifiPcieOnly', 'WifiFull = 1, WifiPcieOnly = 3')
probe = replace(probe, 'const unsigned defaultDelay = mode == WifiFirmwareOnly ? 35 : 75;', 'constexpr unsigned defaultDelay = 75;')
start = probe.index('    if (mode == WifiFirmwareOnly) {')
end = probe.index('    Window gcc={},tlmm={};', start)
probe = probe[:start] + probe[end:]
probe = replace(probe, 'enabled < WifiFull || enabled > WifiPcieOnly', '(enabled != WifiFull && enabled != WifiPcieOnly)')
probe = replace(probe, 'GTSWIFI182 phase=runtime-handoff', 'GTSWIFI184 phase=runtime-handoff')

runtime = (previous / 'sources/GtsWifiRuntime178.cpp').read_text()
runtime = replace(runtime, 'bool softwareReady, busMasterRequested;', 'bool busMasterRequested;')
start = runtime.index('extern "C" int gts_wifi_prepare182(void) {')
end = runtime.index('extern "C" void gts_wifi_quiesce178', start)
runtime = runtime[:start] + runtime[end:]
runtime = replace(runtime, 'if (!softwareReady || !cfg', 'if (!cfg')
runtime = replace(runtime, ' kprintf("GTSWIFI182 phase=capabilities\\n");', ''' kprintf("GTSWIFI184 phase=prepare-firmware\\n");
 const int prepared = gts_wifi_firmware_prepare178();
 if (prepared) {
  kprintf("GTSWIFI184 firmware-status=%d\\n", prepared);
  park("firmware-preparation");
 }
 kprintf("GTSWIFI184 phase=prepare-mac\\n");
 if (!prepareMac()) park("missing-stable-chip-id");
 kprintf("GTSWIFI184 phase=capabilities\\n");''')
runtime = replace(runtime, ' int r=gts_wifi_dma_prepare178(&dma);',
                  ' kprintf("GTSWIFI184 phase=dma-prepare\\n");\n int r=gts_wifi_dma_prepare178(&dma);')

firmware = (previous / 'sources/GtsWifiFirmware178.cpp').read_text()
firmware = replace(firmware, '#include <libkern/zlib.h>', 'extern "C" size_t lz4raw_decode_buffer(uint8_t *, size_t, const uint8_t *, size_t, void *);')
start = firmware.index('  uLongf decodedBytes')
end = firmware.index('  uint8_t digest[32];', start)
firmware = firmware[:start] + '''  kprintf("GTSWIFI184 phase=firmware-lz4 file=%s\\n", f.name);
  const size_t decoded = lz4raw_decode_buffer(owned[i], f.bytes, f.begin, f.packedBytes, nullptr);
  if (decoded != f.bytes) {
   kprintf("GTSWIFI184 decode-failed file=%s bytes=%llu\\n", f.name, (uint64_t)decoded);
   return -5;
  }
''' + firmware[end:]
firmware = firmware.replace('GTSWIFI183 phase=firmware-alloc', 'GTSWIFI184 phase=firmware-alloc')

lz4 = ctypes.CDLL('liblz4.so.1')
lz4.LZ4_compressBound.argtypes = [ctypes.c_int]
lz4.LZ4_compress_HC.argtypes = [ctypes.c_char_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int]
lz4.LZ4_decompress_safe.argtypes = [ctypes.c_char_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
manifest = json.loads((previous / 'firmware.json').read_text())
manifest['compression'] = 'LZ4 raw'
assembly = (workspace / 'work/wifi178/sources/GtsWifiFirmware178.S').read_text()
header = (workspace / 'work/wifi178/sources/GtsWifiManifest178.h').read_text()
header = replace(header, 'size_t bytes;', 'size_t bytes, packedBytes;')
for name, tag in [('amss.bin', 'amss'), ('m3.bin', 'm3'), ('board-2.bin', 'board2'), ('board.bin', 'board')]:
    entry = manifest['files'][name]
    original = package / f'GtsWifiFw178-{tag}.bin'
    raw = original.read_bytes()
    assert len(raw) == entry['bytes'] and hashlib.sha256(raw).hexdigest() == entry['sha256']
    buffer = ctypes.create_string_buffer(lz4.LZ4_compressBound(len(raw)))
    size = lz4.LZ4_compress_HC(raw, buffer, len(raw), len(buffer), 12)
    assert size > 0
    packed = buffer.raw[:size]
    check = ctypes.create_string_buffer(len(raw))
    assert lz4.LZ4_decompress_safe(packed, check, size, len(raw)) == len(raw) and check.raw == raw
    compressed = original.with_suffix('.lz4')
    compressed.write_bytes(packed)
    assembly = replace(assembly, original.name, compressed.name)
    header, count = re.subn(r'("' + re.escape(name) + r'",[^\n]+?,' + str(len(raw)) + r'),\{',
                            lambda match: f'{match[1]},{size},{{', header)
    assert count == 1, name
    entry.update(packed_bytes=size, packed_sha256=hashlib.sha256(packed).hexdigest())
print('LZ4 firmware bytes', sum(entry['packed_bytes'] for entry in manifest['files'].values()), flush=True)
(out / 'firmware.json').write_text(json.dumps(manifest, indent=2))

sources = {'WifiProbe.cpp': probe, 'GtsWifiRuntime178.cpp': runtime, 'GtsWifiFirmware178.cpp': firmware,
           'GtsWifiFirmware178.S': assembly, 'GtsWifiManifest178.h': header}
for name, source in sources.items():
    (package / name).write_text(source)
    (out / 'sources' / name).write_text(source)

config = (previous / 'firmware-final/payload-verified/EFI/UniXNU/unixnu.toml').read_text()
preamble, boot, _, pcie, restart, power = config.split('[[entry]]')
enabled = replace(boot, 'args = "', 'args = "gts-wifi=1 ')
safe = replace(boot, 'id = "xnu"', 'id = "xnu-safe"')
safe = replace(safe, 'title = "Boot"', 'title = "Boot (Wi-Fi off)"')
path = out / 'metadata/unixnu.toml'
path.write_text('[[entry]]'.join([preamble, enabled, safe, pcie, restart, power]))
subprocess.run(['mcopy', '-o', '-i', str(out / 'metadata/payload.img'),
                str(path), '::/EFI/UniXNU/unixnu.toml'], check=True)
