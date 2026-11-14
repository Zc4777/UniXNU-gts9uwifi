from pathlib import Path
import difflib
import shutil

workspace = Path(__file__).resolve().parents[1]
out = workspace / 'work/gpu194'
root = Path.home() / 'unixnu-work'
board = root / 'UniXNU-gts9uwifi'
header = board / 'package/GtsUserdataGpu169.h'
before = header.read_text()
assert before.count('bootBytes>8*1024*1024') == 1
after = before.replace('bootBytes>8*1024*1024', 'bootBytes>16*1024*1024')
assert after.count('gtsLoad32_169(boot+8)!=17)') == 1
after = after.replace('gtsLoad32_169(boot+8)!=17)', 'gtsLoad32_169(boot+8)!=17 && gtsLoad32_169(boot+8)!=18)')
header.write_text(after)
(out / 'sources' / header.name).write_text(after)
xnu = root / 'UniXNU/out/gts9uwifi/ipados-17.7.11-21H461/gts9uwifi/tree/.cache/xnu-work/bsd/kern/kern_exec.c'
baseline = out / 'sources/kern_exec194.before-webkit.c'
if not baseline.exists():
    shutil.copyfile(xnu, baseline)
before = baseline.read_text()
assert before.count('native_gpu_addon_files != 19)') == 1
after = before.replace('native_gpu_addon_files != 19)', 'native_gpu_addon_files != 19 && native_gpu_addon_files != 20)')
assert after.count('native_gpu_addon_files == 19)') == 1
after = after.replace('native_gpu_addon_files == 19)', 'native_gpu_addon_files == 19 || native_gpu_addon_files == 20)')
needle = '''		    native_gpu_addon2_stage, native_gpu_addon2_status, native_gpu_addon_stage, native_gpu_addon_status);
		return;
	}
	uint32_t probe117 = 0;'''
replacement = '''		    native_gpu_addon2_stage, native_gpu_addon2_status, native_gpu_addon_stage, native_gpu_addon_status);
		/* This startup branch used to return before the shared WebKit cryptex
		 * view below. Safari's own suggestions worked but its content/network
		 * extensions could not be found through /System/Cryptexes/OS. */
		native_cryptex_os_view(p, scratch);
		printf("GTSWEB194 cryptex-stage=%d error=%d\\n", native_cryptex_os_stage, native_cryptex_os_status);
		if (native_cryptex_os_stage == 5 && !native_cryptex_os_status) {
			native_ls_store_drop(p, scratch);
			printf("GTSWEB194 launchservices-cache=%d\\n", native_ls_store_status);
		}
		return;
	}
	uint32_t probe117 = 0;'''
assert after.count(needle) == 1
after = after.replace(needle, replacement)
assert after.count('"/private/var/ngpu/ls-store-rebuilt-1"') == 1
after = after.replace('"/private/var/ngpu/ls-store-rebuilt-1"', '"/private/var/ngpu/ls-store-rebuilt-web194"')
name = 'zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz-web194-cryptex.patch'
(board / 'patches/xnu' / name).write_text(''.join(difflib.unified_diff(
    before.splitlines(True), after.splitlines(True), fromfile='a/bsd/kern/kern_exec.c', tofile='b/bsd/kern/kern_exec.c')))
series = board / 'patches/xnu/series'
content = series.read_text()
if name not in content:
    series.write_text(content.rstrip() + '\n' + name + '\n')
(out / 'sources/kern_exec194.c').write_text(after)
print('Finalized194 boot addon18/merged20, restored existing WebKit cryptex view on active startup branch', flush=True)
