from pathlib import Path
import subprocess, json, os

ROOT = Path('/home/zc4777/unixnu-work')
OUT = Path(__file__).resolve().parent / 'github-handoff'
OUT.mkdir(exist_ok=True)
names = ['UniXNU-gts9uwifi', 'UniXNU', 'ShengUfs', 'QcomXnuUsbDebug-gts175', 'Ath12kWifi', 'tools/gts-upstream200/Adreno740', 'tools/gts-upstream200/ArmCpu', 'tools/gts-upstream200/ArmDTPlatform', 'tools/gts-upstream200/GopFramebuffer', 'tools/gts-upstream200/ArmSmmu4K', 'tools/gts-upstream200/AdrenoFirmware', 'tools/gts-upstream200/AdrenoPM4', 'tools/gts-upstream200/sm8550', 'tools/gts-metal194', 'tools/gts-turnip199']
def run(args, cwd):
    p = subprocess.run(args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return p.returncode, p.stdout.decode(errors='replace')

audit = []
for name in names:
    p = ROOT / name
    item = {'name': name, 'exists': p.exists()}
    if p.is_dir():
        code, top = run(['git', 'rev-parse', '--show-toplevel'], p)
        item['git_root'] = top.strip() if code == 0 else None
        if code == 0:
            item['head'] = run(['git', 'rev-parse', 'HEAD'], p)[1].strip()
            item['status'] = run(['git', 'status', '--short', '--untracked-files=normal'], p)[1]
        else:
            item['children'] = [c.name for c in p.iterdir()][:60]
        item['instructions'] = [str(f.relative_to(p)) for f in p.rglob('AGENTS.md') if not any(x in f.parts for x in ['.git', '.cache', 'build', 'out', 'node_modules'])][:50] if name == 'UniXNU-gts9uwifi' else []
        if name == 'UniXNU-gts9uwifi':
            code, files = run(['git', 'ls-files', '-co', '--exclude-standard', '-z'], p)
            inventory = []
            for f in set(files.split('\0')) - {''}:
                fp = p / f
                if fp.is_file():
                    inventory.append({'path': f, 'bytes': fp.stat().st_size, 'symlink': fp.is_symlink()})
            item['files'] = sorted(inventory, key=lambda x: x['path'])
        for f in ['AGENTS.md', 'source.json', 'upstream.json', 'manifest.json']:
            if (p / f).is_file():
                item[f] = (p / f).read_text(errors='replace')[:5000]
    audit.append(item)

(OUT / 'source-audit.json').write_text(json.dumps(audit, indent=2))
for a in audit:
    print('SOURCE', a['name'], a.get('head'), a.get('git_root'))
    if 'files' in a:
        print('BOARD_FILES', len(a['files']), 'BYTES', sum(f['bytes'] for f in a['files']))
        print('BOARD_TOP', json.dumps(sorted(a['files'], key=lambda x: -x['bytes'])[:16]))
        print('BOARD_INSTRUCTIONS', a['instructions'])
        print('BOARD_STATUS', a.get('status', '')[:12000])
    else:
        print('DETAIL', json.dumps({k:v for k,v in a.items() if k not in ['name','head','git_root']})[:10000])

print('GIT_CREDENTIAL_HELPERS', run(['git', 'config', '--get-all', 'credential.helper'], ROOT))
