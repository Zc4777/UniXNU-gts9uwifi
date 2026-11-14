"""Preserve the stopped project's working sources without changing its checkouts."""
from pathlib import Path
import hashlib, json, os, re, shutil, subprocess, sys

WS = Path(__file__).resolve().parents[1]
BASE = Path('/home/zc4777/unixnu-work')
BOARD = BASE/'UniXNU-gts9uwifi'
OUT = WS/'work/github-handoff'
DEST = OUT/'repository'
REMOTE = 'https://github.com/zc47796741-pixel/UniXNU-gts9uwifi.git'
TEXT = {'.c','.cc','.cpp','.h','.hpp','.inc','.S','.s','.mm','.m','.py','.sh','.rs','.toml','.lock','.json','.md','.txt','.patch','.plist','.xml','.dts','.dtsi','.defconfig','.cfg','.ini','.yaml','.yml','.cmake','.map','.in','.ninja','.service','.entitlements','.asm','.dec','.dsc','.fdf','.inf','.uni','.hii','.vfr'}
SPECIAL = {'LICENSE','COPYING','NOTICE','Makefile','CMakeLists.txt','meson.build','meson_options.txt','series','.gitignore','.gitattributes','.gitmodules','Cargo.lock','Cargo.toml'}
SKIP_DIRS = {'.git','.cache','__pycache__','build','Build','out','target','node_modules','.venv','venv','.local','Conf','Mu_Basecore'}
SECRET_NAMES = {'.env','local.toml','id_rsa','id_ed25519','credentials','credentials.json','config.json'}
PRIVATE_HEADERS = {'GtsGmuFirmware74.h','GtsGmuFirmware177.h','GtsGpuSqe85.h','GtsGpuSqe86.h','GtsGpuSqe87.h','GtsGpuZapAsset110.h'}
private = []
modules = []

def run(args, cwd=None, binary=False):
    p = subprocess.run(args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode:
        raise RuntimeError(f'{args[:3]}: {p.stderr.decode(errors="replace")[:1600]}')
    return p.stdout if binary else p.stdout.decode(errors='replace').strip()

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def allowed(p):
    return p.name not in SECRET_NAMES and (p.suffix in TEXT or p.name in SPECIAL or p.name.endswith('_defconfig'))

def copy_file(src, dst):
    if src.name in PRIVATE_HEADERS or src.suffix in {'.lz4','.zlib','.bin','.mbn','.fw'}:
        private.append({'path': str(dst.relative_to(DEST)), 'bytes':src.stat().st_size, 'sha256':digest(src), 'reason':'Generated header containing owner-provided Samsung/Qualcomm firmware; restore from the matching original firmware with the preserved generation scripts.'})
        return
    if not allowed(src):
        return
    if src.stat().st_size > 8*1024*1024:
        raise RuntimeError(f'Unexpected large source: {src}')
    raw = src.read_bytes()
    if b'\0' in raw[:8192]:
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(raw)
    dst.chmod(src.stat().st_mode & 0o777)

def copy_tree(src, dst):
    for current, dirs, files in os.walk(src, followlinks=False):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith('.local')]
        for name in files:
            p = Path(current)/name
            if p.is_symlink():
                continue
            copy_file(p, dst/p.relative_to(src))

def git_metadata(p):
    item = {}
    q = subprocess.run(['git','rev-parse','--show-toplevel'],cwd=p,capture_output=True,text=True)
    if q.returncode == 0 and Path(q.stdout.strip()).resolve() == p.resolve():
        item['commit'] = run(['git','rev-parse','HEAD'],p)
        q = subprocess.run(['git','config','--get','remote.origin.url'],cwd=p,capture_output=True,text=True)
        item['upstream'] = re.sub(r'(https?://)[^/@\s]+:[^/@\s]+@',r'\1REDACTED@',q.stdout.strip())
        item['working_tree_status'] = run(['git','status','--short','--untracked-files=normal'],p)
    for name in ['.source-revision.json','source.json','upstream.json']:
        if (p/name).is_file():
            item[name] = json.loads((p/name).read_text())
    return item

OUT.mkdir(exist_ok=True)
if DEST.exists():
    raise SystemExit(f'Publication staging directory already exists: {DEST}')
run(['git','clone','--no-hardlinks','--no-checkout',str(BOARD),str(DEST)])
run(['git','config','core.autocrlf','false'],DEST)
run(['git','config','core.filemode','false'],DEST)
run(['git','remote','set-url','origin',REMOTE],DEST)
# Keep the original history and index, then mirror the current board sources.
run(['git','read-tree','HEAD'],DEST)
tracked = run(['git','ls-files','-co','--exclude-standard','-z'],BOARD,binary=True)
for raw in sorted(set(tracked.split(b'\0')) - {b''}):
    name = os.fsdecode(raw)
    p = BOARD/name
    if p.is_file() and not p.is_symlink():
        copy_file(p,DEST/name)

module_paths = {
    'ShengUfs':'ShengUfs',
    'QcomXnuUsbDebug-gts175':'QcomXnuUsbDebug-gts175',
    'Ath12kWifi':'Ath12kWifi',
    **{f'tools/gts-upstream200/{n}':f'upstream200/{n}' for n in ['Adreno740','AdrenoMetal','ArmCpu','ArmDTPlatform','GopFramebuffer','ArmSmmu4K','AdrenoFirmware','AdrenoPM4','sm8550']},
    **{f'UniXNU/drivers/{n}':f'core-local/{n}' for n in ['Adreno740','AdrenoMetal','AppleKeyStoreState','ArmCpu','ArmDTPlatform','DarwinBoot','GopFramebuffer','RamBlock']},
    'UniXNU/kits/VerifiedRoot':'core-local/VerifiedRoot',
}
for local, target in module_paths.items():
    p=BASE/local
    if p.is_dir():
        copy_tree(p,DEST/'handoff/modules'/target)
        modules.append({'path':f'handoff/modules/{target}','original_location':local,**git_metadata(p)})

# Core modifications are an overlay on the exact base, including removed files.
core=BASE/'UniXNU'
core_info=git_metadata(core)
changed=run(['git','diff','HEAD','--name-only','--diff-filter=ACMRTUXB','-z'],core,binary=True)
untracked=run(['git','ls-files','--others','--exclude-standard','-z'],core,binary=True)
for raw in set(changed.split(b'\0')+untracked.split(b'\0'))-{b''}:
    name=os.fsdecode(raw)
    p=core/name
    if p.is_file() and not p.is_symlink():
        copy_file(p,DEST/'handoff/core-overlay'/name)
removed=run(['git','diff','HEAD','--name-only','--diff-filter=D','-z'],core,binary=True)
core_info['deleted_files']=[os.fsdecode(x) for x in removed.split(b'\0') if x]

# Preserve the scripts and patch series actually used for the isolated toolchains.
for local in ['tools/gts-metal194/scripts','tools/gts-turnip199/scripts','tools/gts-turnip199/patches']:
    p=BASE/local
    if p.exists(): copy_tree(p,DEST/'handoff/toolchains'/local.split('/')[1]/p.name)
copy_tree(BASE/'tools/gts-metal194/drivers/AdrenoMetal',DEST/'handoff/toolchains/gts-metal194/drivers/AdrenoMetal')

# Local scripts are historical records; their absolute inputs remain documented.
for p in (WS/'work').iterdir():
    if p.is_file(): copy_file(p,DEST/'handoff/history/work'/p.name)
for p in (WS/'outputs').iterdir():
    if p.is_file() and p.suffix in {'.md','.json','.txt'}:
        copy_file(p,DEST/'handoff/reports'/p.name)
for rel in ['work/gpu194/upstream.json','work/gpu194/userspace-build.json','work/gpu199/userspace-build.json','work/gpu200/userspace-build.json','work/gpu205/userspace-build.json','work/gpu205/firmware.json','work/gpu205/metadata/unixnu.toml','work/gpu205/kernel/build-success.json','work/gpu200/BUILD_PROGRESS.md']:
    p=WS/rel
    if p.is_file(): copy_file(p,DEST/'handoff/build-records'/rel)
fproject=Path('/mnt/f/Tab S9 Ultra WIFI')
for name in ['docs','uefi-gts9uwifi']:
    if (fproject/name).is_dir(): copy_tree(fproject/name,DEST/'handoff/earlier-workspace'/name)

# New documentation supersedes the obsolete pre-bring-up README.
copy_file(DEST/'README.md',DEST/'docs/README-before-handoff.md')
summary=(OUT/'README.publish.md').read_text()
(DEST/'README.md').write_text(summary)
(DEST/'handoff/HANDOFF.md').write_text((OUT/'HANDOFF.publish.md').read_text())
(DEST/'handoff/BUILDING.md').write_text((OUT/'BUILDING.publish.md').read_text())
manifest={'date':'2026-11-14','maintenance':'stopped','device':'Samsung Galaxy Tab S9 Ultra Wi-Fi SM-X910 / gts9uwifi / SM8550-AC','last_artifact':'boot-wifi-driver-v205.tar','last_artifact_sha256':'7e60b771f6e72964c2937693a101283595ff01e77af9fb236a3ceea0482db5d0','core':core_info,'modules':modules,'private_inputs':private,'notes':['This is a source handoff, not a tested clean-room rebuild.','Original checkouts and their Git index states are retained unchanged.','The ArmCpu snapshot preserves the working file used by the build; its source checkout still has an unmerged index entry.','No serial device access, firmware build, flash, or post-build test was performed for this handoff.']}
(DEST/'handoff/sources.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
(DEST/'handoff/private-inputs.json').write_text(json.dumps(private,indent=2)+'\n')
with (DEST/'.gitignore').open('a') as f:
    f.write('\n# Handoff: owner-provided firmware, OS payloads and credentials stay local.\n*.lz4\n*.zlib\n*.tar\n*.zip\n*.pem\n*.key\n.env*\n')

files=[p for p in DEST.rglob('*') if p.is_file() and '.git' not in p.relative_to(DEST).parts]
flags=[]
patterns=[rb'gh[pousr]_[A-Za-z0-9]{30,}',rb'github_pat_[A-Za-z0-9_]{30,}',rb'-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----',rb'(?i)(?:password|psk)\s*[:=]\s*[\"\'][^\"\'\n]{8,}[\"\']']
for p in files:
    data=p.read_bytes()
    for pattern in patterns:
        if re.search(pattern,data): flags.append(str(p.relative_to(DEST)))
report={'files':len(files),'bytes':sum(p.stat().st_size for p in files),'largest':sorted([{'path':str(p.relative_to(DEST)),'bytes':p.stat().st_size} for p in files],key=lambda a:-a['bytes'])[:15],'review_paths':sorted(set(flags)),'private_inputs':len(private)}
(OUT/'prepared-summary.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2),flush=True)
print('PREPARED',DEST,flush=True)
