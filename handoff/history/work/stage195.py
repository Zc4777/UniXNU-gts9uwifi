from pathlib import Path
import difflib
import shutil

workspace = Path(__file__).resolve().parents[1]
previous = workspace / 'work/gpu194'
out = workspace / 'work/gpu195'
root = Path.home() / 'unixnu-work'
board = root / 'UniXNU-gts9uwifi'
for name in ('kernel', 'metadata', 'sources'):
    (out / name).mkdir(parents=True, exist_ok=True)
for name in ('payload.img', 'unixnu.toml', 'kernel.macho.gpuaddon', 'kernel.macho.trustcache', 'kernel.macho.adt', 'checks.json'):
    shutil.copyfile(previous / 'metadata' / name, out / 'metadata' / name)
shutil.copyfile(previous / 'firmware.json', out / 'firmware.json')

xnu = root / 'UniXNU/out/gts9uwifi/ipados-17.7.11-21H461/gts9uwifi/tree/.cache/xnu-work/bsd/kern/kern_exec.c'
baseline = out / 'sources/kern_exec.baseline.c'
if not baseline.exists():
    shutil.copyfile(xnu, baseline)
before = baseline.read_text()
needle = '''	int resid = 0;
	error = vn_rdwr(UIO_WRITE, vp, (caddr_t)(uintptr_t)data, (int)size, 0, UIO_SYSSPACE, IO_NOAUTH | IO_UNIT, vfs_context_ucred(ctx),
	    &resid, vfs_context_proc(ctx));
	if (!error && resid) {
		error = EIO;
	}'''
replacement = '''	/* A bridge can be larger than 16MiB. Keep each filesystem write bounded;
	 * a rejected large IO_UNIT must not disable every boot addon mount. */
	const uint32_t chunk195 = 64 * 1024;
	uint64_t written195 = 0;
	while (!error && written195 < size) {
		const int length195 = (int)(size - written195 < chunk195 ? size - written195 : chunk195);
		int resid195 = 0;
		error = vn_rdwr(UIO_WRITE, vp, (caddr_t)(uintptr_t)(data + written195), length195, (off_t)written195,
		    UIO_SYSSPACE, IO_NOAUTH | IO_UNIT, vfs_context_ucred(ctx), &resid195, vfs_context_proc(ctx));
		if (!error && resid195) error = EIO;
		if (!error) written195 += (unsigned)length195;
	}
	if (size > chunk195 || error) {
		printf("GTSINSTALL195 path=%s write=%llu/%llu chunk=%u error=%d\\n", path,
		    (unsigned long long)written195, (unsigned long long)size, chunk195, error);
	}'''
assert before.count(needle) == 1
after = before.replace(needle, replacement)
needle = '''		int error = data ? native_gpu_addon_inflate(addon + at, packed, data, size) : ENOMEM;
		if (!error) {'''
replacement = '''		int error = data ? native_gpu_addon_inflate(addon + at, packed, data, size) : ENOMEM;
		if (error) printf("GTSINSTALL195 path=%s stage=inflate bytes=%llu packed=%llu error=%d\\n", path,
		    (unsigned long long)size, (unsigned long long)packed, error);
		if (!error) {'''
assert after.count(needle) == 1
after = after.replace(needle, replacement)
needle = '''		} else if (error) {
			native_gpu_addon_failed++;'''
replacement = '''		} else if (error) {
			printf("GTSINSTALL195 path=%s stage=install bytes=%llu error=%d\\n", path, (unsigned long long)size, error);
			native_gpu_addon_failed++;'''
assert after.count(needle) == 1
after = after.replace(needle, replacement)
patch_name = 'zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz-installer195-bounded-write.patch'
(board / 'patches/xnu' / patch_name).write_text(''.join(difflib.unified_diff(
    before.splitlines(True), after.splitlines(True), fromfile='a/bsd/kern/kern_exec.c', tofile='b/bsd/kern/kern_exec.c')))
series = board / 'patches/xnu/series'
entries = series.read_text()
if patch_name not in entries:
    series.write_text(entries.rstrip() + '\n' + patch_name + '\n')
(out / 'sources/kern_exec.c').write_text(after)
print('Staged195 bounded64KiB addon writes and per-file failure diagnostics;194 payload unchanged', flush=True)
