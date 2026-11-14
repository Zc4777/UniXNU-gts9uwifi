from pathlib import Path
import json
import shutil
import subprocess

workspace = Path(__file__).resolve().parents[1]
out = workspace / 'work/gpu200'
root = Path.home() / 'unixnu-work'
board = root / 'UniXNU-gts9uwifi'
stage = root / 'tools/gts-upstream200'
before = out / 'before200/board/scripts/build-gts-gmu-context72.py'
text = before.read_text()
text = text.replace("'NativeAdrenoCpu','NativeAdrenoMemory'", "'NativeAdrenoCpu','NativeAdrenoPool','NativeAdrenoMemory'")
# Use the complete upstream CPU/cache and VM implementations. The old board
# substitutions predate synchronized buffers and the external pool.
start = text.index(" if original.name=='NativeAdrenoCpu.cpp':")
end = text.index(" if source.name=='NativeAdrenoMemory.cpp':", start)
text = text[:start] + text[end:]
text = text.replace("  text=runpy.run_path(str(ROOT/'scripts/gts-cache-batch156.py'))['memory'](text)\n", '')
text = text.replace("zero131='if(status==kIOReturnSuccess && !write_combined && !cleaned)'",
                    "zero131='if(status==kIOReturnSuccess && descriptor_ && !write_combined && !cleaned)'")
text = text.replace("text=text.replace(zero131,'if(status==kIOReturnSuccess && !cleaned)')",
                    "text=text.replace(zero131,'if(status==kIOReturnSuccess && descriptor_ && !cleaned)')")
start = text.index(" if original.name=='NativeAdrenoSubmit.cpp':")
end = text.index(" if original.name=='NativeAdrenoVm.cpp':", start)
text = text[:start] + text[end:]
start = text.index(" if original.name=='NativeAdrenoVm.cpp':")
end = text.index(" if original.name=='NativeAdrenoRing.cpp':", start)
text = text[:start] + text[end:]
# Retain Samsung's successful early serial test framing, with the complete
# upstream framed, timestamp and preemption paths used in normal operation.
start = text.index(" if original.name=='NativeAdrenoRing.cpp':")
end = text.index(" if original.name in ('NativeAdrenoGmuMemory.cpp'", start)
# This span includes the obsolete second Submit override as well.
replacement = ''' if original.name=='NativeAdrenoRing.cpp':
  text=runpy.run_path(str(ROOT/'scripts/gts-runtime200.py'))['ring200'](source.read_text())
  source=OUT/'NativeAdrenoRing.compat200.cpp';source.write_text(text);generated[str(source.relative_to(ROOT))]=hashlib.sha256(source.read_bytes()).hexdigest()
'''
text = text[:start] + replacement + text[end:]
text = text.replace("source.write_text(compat85['context85'](original.read_text()))",
    "source.write_text(runpy.run_path(str(ROOT/'scripts/gts-runtime200.py'))['context200'](original.read_text()))")
# The full current Publish translation unit keeps its interrupt-driven fence
# wakes, memory-view ownership and hang/recovery logic. Board admission and
# the original IOKit ABI hooks remain as narrow generated overlays.
text = text.replace(" if original.name=='NativeAdrenoUserClient.cpp':\n  text=source.read_text().replace('task_get_gpu_role(current_task())','0').replace('const bool background=role==PRIO_DARWIN_GPU_BACKGROUND || role==PRIO_DARWIN_GPU_UTILITY;','const bool background=role!=0;')",
    " if original.name=='NativeAdrenoUserClient.cpp':\n  text=runpy.run_path(str(ROOT/'scripts/gts-runtime200.py'))['userclient200'](source.read_text())")
# iOS17 has no descriptor-close notification SPI. Keep the upstream's
# availability guard and its system-descriptor fallback instead of linking a
# weak branch at address zero in the static native kernel.
needle = "  text=runpy.run_path(str(ROOT/'scripts/gts-desktop-compat144.py'))['publisher144'](text)"
assert text.count(needle) == 1
text = text.replace(needle, "  text=runpy.run_path(str(ROOT/'scripts/gts-runtime200.py'))['publish200'](text)\n" + needle)
(board / 'scripts/build-gts-gmu-context72.py').write_text(text)
(out / 'sources').mkdir(exist_ok=True)
(out / 'sources/build-gts-gmu-context72.py').write_text(text)

# Overlay the proven Samsung SMP start protocol onto the full updated CPU.
cpu_source = root / 'UniXNU/drivers/ArmCpu'
cpu_target = stage / 'ArmCpu'
patch = out / 'before200/ArmCpu.local.diff'
if not (cpu_target / '.git').exists():
    subprocess.run(['git', 'init', '-q', str(cpu_target)], check=True)
    git_dir = Path(subprocess.check_output(['git', '-C', str(cpu_source), 'rev-parse', '--absolute-git-dir'], text=True).strip())
    (cpu_target / '.git/objects/info/alternates').write_text(str(git_dir / 'objects') + '\n')
    revision = next(row['revision'] for row in json.loads((out / 'upstream-sources.json').read_text()) if row['name'] == 'ArmCpu')
    subprocess.run(['git', '-C', str(cpu_target), 'update-ref', 'HEAD', revision], check=True)
    subprocess.run(['git', '-C', str(cpu_target), 'read-tree', revision], check=True)
    result = subprocess.run(['git', '-C', str(cpu_target), 'apply', '--3way', str(patch)], text=True, capture_output=True)
    (out / 'cpu-merge.log').write_text(result.stdout + result.stderr)
    print('CPU overlay merge exit', result.returncode, flush=True)
for name in ('ArmCpuStartupPlan.h', 'ArmCpuStartupReady.h'):
    shutil.copyfile(cpu_source / name, cpu_target / name)
print('Staged200 complete upstream compile units and Samsung overlay entry points', flush=True)
