from pathlib import Path
import difflib
import shutil

workspace = Path(__file__).resolve().parents[1]
previous = workspace / 'work/wifi189'
out = workspace / 'work/wifi190'
root = Path.home() / 'unixnu-work'
board = root / 'UniXNU-gts9uwifi'
for name in ('kernel', 'metadata', 'sources'):
    (out / name).mkdir(parents=True, exist_ok=True)
for name in ('payload.img', 'checks.json', 'unixnu.toml'):
    shutil.copyfile(previous / 'metadata' / name, out / 'metadata' / name)
shutil.copyfile(previous / 'firmware.json', out / 'firmware.json')


def baseline(path):
    saved = out / 'sources' / (path.stem + '.baseline' + path.suffix)
    if not saved.exists():
        shutil.copyfile(path, saved)
    return saved.read_text()


def replace(source, old, new):
    assert source.count(old) == 1, old
    return source.replace(old, new)


header_path = board / 'package/GtsUserdataGpu169.h'
header = baseline(header_path)
header = replace(header, '(gtsLoad32_169(boot+8)!=12 && gtsLoad32_169(boot+8)!=14)',
                 '(gtsLoad32_169(boot+8)!=12 && gtsLoad32_169(boot+8)!=14 && gtsLoad32_169(boot+8)!=16)')
header_path.write_text(header)
(out / 'sources' / header_path.name).write_text(header)

# The boot package has sixteen files. Fresh userdata adds the two existing,
# SHA256-pinned support libraries, so the actual installed package has eighteen.
xnu = root / 'UniXNU/out/gts9uwifi/ipados-17.7.11-21H461/gts9uwifi/tree/.cache/xnu-work/bsd/kern/kern_exec.c'
original = baseline(xnu)
updated = replace(original, 'native_gpu_addon_files != 17)',
                   'native_gpu_addon_files != 17 && native_gpu_addon_files != 18)')
updated = replace(updated, 'native_gpu_addon_files == 17)',
                   'native_gpu_addon_files == 17 || native_gpu_addon_files == 18)')

# Invalidate the old hardware capability cache once, preserving its contents.
# Settings can then evaluate the WLAN device added in v189 on this boot.
needle = '''int length=native_legacy_chosen_scale==1
            ? snprintf(backup,sizeof(backup),"%s.unixnu-scale51-backup",paths[i])
            : snprintf(backup,sizeof(backup),"%s.unixnu-scale%u-v159-backup",paths[i],native_legacy_chosen_scale);'''
updated = replace(updated, needle, '''unsigned wifi190=0;
        PE_parse_boot_argn("gts-wifi",&wifi190,sizeof(wifi190));
        int length=wifi190==1
            ? snprintf(backup,sizeof(backup),"%s.unixnu-wifi190-backup",paths[i])
            : native_legacy_chosen_scale==1
                ? snprintf(backup,sizeof(backup),"%s.unixnu-scale51-backup",paths[i])
                : snprintf(backup,sizeof(backup),"%s.unixnu-scale%u-v159-backup",paths[i],native_legacy_chosen_scale);''')
patch_name = 'zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz-wifi190-install.patch'
(board / 'patches/xnu' / patch_name).write_text(''.join(difflib.unified_diff(
    original.splitlines(True), updated.splitlines(True), fromfile='a/bsd/kern/kern_exec.c', tofile='b/bsd/kern/kern_exec.c')))
series = board / 'patches/xnu/series'
entries = series.read_text()
if patch_name not in entries:
    series.write_text(entries.rstrip() + '\n' + patch_name + '\n')
(out / 'sources/kern_exec.c').write_text(updated)
