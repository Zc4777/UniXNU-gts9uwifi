from pathlib import Path
import json
import shutil

workspace = Path(__file__).resolve().parents[1]
metadata198 = workspace / 'work/gpu198/metadata'
baseline198 = workspace / 'work/wifi-gpu177/firmware-final/manifest.json'


def make_payload198(source, kernel, out):
    require = g['require']
    require(source.stat().st_size == 84 * g['MIB'], 'source payload must remain 84MiB')
    run = g['run']; files_under = g['files_under']; hash_file = g['hash_file']; Fat32 = g['Fat32']; align = g['align']
    pad_path = g['PAD_PATH']; kernel_path = g['KERNEL_PATH']
    addon_path = 'EFI/UniXNU/Payloads/kernel.macho.gpuaddon'
    trust_path = 'EFI/UniXNU/Payloads/kernel.macho.trustcache'
    stage = out / 'payload-stage'; stage.mkdir()
    run(['mcopy', '-s', '-i', source, '::/EFI', stage], log=out / 'payload-extract.log')
    before = files_under(stage)
    require(kernel_path in before and addon_path in before, 'source kernel/addon missing')
    shutil.copyfile(kernel, stage / kernel_path)
    shutil.copyfile(metadata198 / 'kernel.macho.gpuaddon', stage / addon_path)
    shutil.copyfile(metadata198 / 'kernel.macho.trustcache', stage / trust_path)
    (stage / pad_path).unlink()
    expected = files_under(stage)
    for name, checksum in before.items():
        if name not in (kernel_path, addon_path, trust_path, pad_path):
            require(expected[name] == checksum, 'unexpected metadata change: ' + name)
    image = out / 'payload.img'
    run(['mformat', '-C', '-F', '-T', str(84 * 2048), '-v', 'GTS9UWIFIES', '-N', '53484e47', '-i', image, '::'], log=out / 'payload-format.log')
    unit = Fat32(image.read_bytes()).unit
    addon_allocated = align((stage / addon_path).stat().st_size, unit)
    # Use the former 24MiB all-zero lead allocation for the addon too. The
    # kernel still begins after exactly the same 24MiB cluster budget.
    pad_size = 24 * g['MIB'] - addon_allocated
    require(pad_size > 0, 'addon exceeds existing lead allocation')
    pad_stage = out / 'pad-stage/EFI/UniXNU';pad_stage.mkdir(parents=True)
    pad = pad_stage / 'pad.bin';pad.write_bytes(bytes(pad_size))
    run(['mcopy', '-i', image, '-s', '-Q', '-m', out / 'pad-stage/EFI', '::/'], log=out / 'payload-pad.log')
    run(['mmd', '-i', image, '::/EFI/UniXNU/Payloads'], log=out / 'payload-directory.log')
    run(['mcopy', '-i', image, '-m', stage / addon_path, '::/' + addon_path], log=out / 'payload-addon.log')
    run(['mcopy', '-i', image, '-m', stage / kernel_path, '::/' + kernel_path], log=out / 'payload-kernel.log')
    remainder = out / 'payload-remainder'
    shutil.copytree(stage / 'EFI', remainder / 'EFI', ignore=shutil.ignore_patterns('kernel.macho', 'kernel.macho.gpuaddon'))
    run(['mcopy', '-i', image, '-s', '-Q', '-m', remainder / 'EFI', '::/'], log=out / 'payload-copy.log')
    verify = out / 'payload-verified';verify.mkdir()
    run(['mcopy', '-s', '-i', image, '::/EFI', verify], log=out / 'payload-readback.log')
    got = files_under(verify);expected[pad_path] = hash_file(pad)
    require(got == expected, 'candidate FAT readback differs')
    volume = Fat32(image.read_bytes())
    pad_chain, pad_bytes = volume.lookup(pad_path)
    addon_chain, addon_bytes = volume.lookup(addon_path)
    kernel_chain, kernel_bytes = volume.lookup(kernel_path)
    require(pad_bytes + align(addon_bytes, unit) == 24 * g['MIB'], 'lead allocation changed')
    require(max(pad_chain) < min(addon_chain) and max(addon_chain) < min(kernel_chain), 'invalid allocation order')
    require(kernel_bytes == kernel.stat().st_size, 'kernel truncated')
    kernel_offset = volume.start + (kernel_chain[0] - 2) * volume.unit
    expected_offset = json.loads(baseline198.read_text())['payload']['kernel_offset_bytes']
    require(kernel_offset == expected_offset, 'kernel start moved from known working177: ' + str((kernel_offset, expected_offset)))
    reload_layout198 = json.loads((metadata198 / 'reload-layout.json').read_text())
    require(addon_chain == list(range(addon_chain[0], addon_chain[-1] + 1)), 'reload requires contiguous addon')
    require(addon_chain[0] == reload_layout198['addon_first_cluster'] and addon_chain[-1] == reload_layout198['addon_last_cluster'], 'reload addon allocation moved')
    require(volume.start + (addon_chain[0] - 2) * volume.unit == reload_layout198['addon_payload_offset'], 'reload byte offset moved')
    require(not any((verify / pad_path).read_bytes()), 'remaining pad must be zero')
    return image, {'preserved_efi_sha256': {key: value for key, value in before.items() if key not in (kernel_path, pad_path, addon_path, trust_path)},
        'candidate_efi_sha256': got, 'pad_bytes': pad_bytes, 'pad_first_cluster': pad_chain[0], 'pad_last_cluster': pad_chain[-1],
        'kernel_first_cluster': kernel_chain[0], 'kernel_min_cluster': min(kernel_chain), 'kernel_offset_bytes': kernel_offset,
        'cluster_bytes': unit, 'leading_allocation_bytes': 24 * g['MIB'], 'addon_before_kernel': True,
        'addon_first_cluster': addon_chain[0], 'addon_last_cluster': addon_chain[-1]}


original = workspace.parents[1] / '2026-11-12/f-tab-s9-ultra-wifi/work/pack-audio170.py'
script = original.read_text().replace("g['patched_dtb']=patch", "g['patched_dtb']=patch\ng['make_payload']=make_payload198")
exec(compile(script, str(original), 'exec'), globals())
