from pathlib import Path
import hashlib
import json
import shutil
import struct

workspace = Path(__file__).resolve().parents[1]
old = workspace / 'work/gpu196'
out = workspace / 'work/gpu197'
board = Path.home() / 'unixnu-work/UniXNU-gts9uwifi'
for name in ('kernel', 'metadata', 'sources'):
    (out / name).mkdir(parents=True, exist_ok=True)
for name in ('payload.img', 'unixnu.toml', 'kernel.macho.gpuaddon', 'kernel.macho.trustcache', 'kernel.macho.adt', 'checks.json'):
    shutil.copyfile(old / 'metadata' / name, out / 'metadata' / name)
shutil.copyfile(old / 'firmware.json', out / 'firmware.json')
addon = (out / 'metadata/kernel.macho.gpuaddon').read_bytes()
manifest = json.loads((old / 'firmware-final/manifest.json').read_text())
with (old / 'firmware-final/boot.img').open('rb') as f:
    header = f.read(4096)
assert header[:8] == b'ANDROID!'
kernel_size = struct.unpack_from('<I', header, 8)[0]
page = struct.unpack_from('<I', header, 36)[0]
assert page == 4096 and struct.unpack_from('<I', header, 40)[0] == 2
ramdisk_start = page + (kernel_size + page - 1) // page * page
# The unchanged addon is contiguous and immediately precedes the fixed kernel
# cluster. The new packer checks these inputs as part of image assembly.
addon_allocation = (len(addon) + 1023) // 1024 * 1024
payload_offset = manifest['payload']['kernel_offset_bytes'] - addon_allocation
offset = ramdisk_start + payload_offset
layout = dict(boot_bytes=len(addon), boot_sha256=hashlib.sha256(addon).hexdigest(),
              ramdisk_start=ramdisk_start, addon_payload_offset=payload_offset,
              addon_boot_offset=offset, addon_first_cluster=manifest['payload']['addon_first_cluster'],
              addon_last_cluster=manifest['payload']['addon_last_cluster'])
(out / 'metadata/reload-layout.json').write_text(json.dumps(layout, indent=2))
source = (workspace / 'work/GtsUserdataGpu197.h').read_text()
for key, value in dict(BOOT_HASH_197=','.join(f'0x{x:02x}' for x in hashlib.sha256(addon).digest()),
                       BOOT_BYTES_197=len(addon), RAMDISK_OFFSET_197=ramdisk_start,
                       ADDON_OFFSET_197=offset).items():
    source = source.replace(key, str(value))
target = board / 'package/GtsUserdataGpu169.h'
baseline = out / 'sources/GtsUserdataGpu169.before197.h'
if not baseline.exists():
    shutil.copyfile(target, baseline)
target.write_text(source)
(out / 'sources/GtsUserdataGpu169.h').write_text(source)
firmware = board / 'package/GtsWifiFirmware178.cpp'
baseline = out / 'sources/GtsWifiFirmware178.before197.cpp'
if not baseline.exists():
    shutil.copyfile(firmware, baseline)
source = baseline.read_text() + '''
// Share the firmware-validated scalar SHA256 with the authenticated boot addon
// reader. This helper performs no radio operation or allocation.
extern "C" void gts_addon_hash197(const uint8_t *data,size_t bytes,uint8_t digest[32]) {
    NativeAdrenoSha256::hash(data,bytes,digest);
}
'''
firmware.write_text(source)
(out / 'sources/GtsWifiFirmware178.cpp').write_text(source)
for name in ('build', 'compact', 'pack', 'pack-audio'):
    source = (workspace / f'work/{name}196.py').read_text().replace('196', '197')
    if name == 'pack-audio':
        needle = "    require(kernel_offset == expected_offset, 'kernel start moved from known working177: ' + str((kernel_offset, expected_offset)))"
        assert source.count(needle) == 1
        source = source.replace(needle, needle + '''
    reload_layout197 = json.loads((metadata197 / 'reload-layout.json').read_text())
    require(addon_chain == list(range(addon_chain[0], addon_chain[-1] + 1)), 'reload requires contiguous addon')
    require(addon_chain[0] == reload_layout197['addon_first_cluster'] and addon_chain[-1] == reload_layout197['addon_last_cluster'], 'reload addon allocation moved')
    require(volume.start + (addon_chain[0] - 2) * volume.unit == reload_layout197['addon_payload_offset'], 'reload byte offset moved')''')
    (workspace / f'work/{name}197.py').write_text(source)
print('Staged197 authenticated read-only boot reload and independent SHA256; no payload/userdata changes', layout, flush=True)
