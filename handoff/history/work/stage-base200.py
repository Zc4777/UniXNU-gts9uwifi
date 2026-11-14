from pathlib import Path
import json
import re
import shutil

workspace = Path(__file__).resolve().parents[1]
out = workspace / 'work/gpu200'
root = Path.home() / 'unixnu-work'
board = root / 'UniXNU-gts9uwifi'
stage = root / 'tools/gts-upstream200'
cpu = stage / 'ArmCpu/ArmCpu.cpp'
text = cpu.read_text()
if '<<<<<<< ours' in text:
    def resolve(match):
        chosen = match.group(2)
        if 'void ArmCpu::startThread' in chosen:
            chosen = chosen.replace('if (all && edge) { ml_cpu_init_completed (); }',
                'if (all && edge) { ml_cpu_init_completed (); armcpu_cpu_init_completed = 1; }')
        return chosen.replace('sheng-smp-gic=1:', 'smp-gic=1:')
    text = re.sub(r'<<<<<<< ours\n(.*?)=======\n(.*?)>>>>>>> theirs\n', resolve, text, flags=re.S)
    assert '<<<<<<<' not in text and '>>>>>>>' not in text
    cpu.write_text(text)
    (out / 'sources/ArmCpu.cpp').write_text(text)

for name in ('kernel', 'metadata', 'userspace'):
    (out / name).mkdir(exist_ok=True)
prior = workspace / 'work/gpu199'
for name in ('payload.img', 'unixnu.toml', 'kernel.macho.gpuaddon', 'kernel.macho.trustcache',
             'kernel.macho.adt', 'checks.json', 'reload-layout.json'):
    target = out / 'metadata' / name
    if not target.exists():
        shutil.copyfile(prior / 'metadata' / name, target)
shutil.copyfile(prior / 'firmware.json', out / 'firmware.json')

for name in ('build', 'compact', 'pack', 'pack-audio'):
    text = (workspace / f'work/{name}199.py').read_text().replace('199', '200')
    if name == 'build':
        text = text.replace("'refer:Adreno740='+str(U/'drivers/Adreno740')", "'refer:Adreno740='+str(U.parent/'tools/gts-upstream200/Adreno740')")
        point = "'--kernelcache',str(U/'out/ipsw/21H461/kernelcache.decompressed')"
        overrides = [('driver', 'ArmCpu'), ('driver', 'ArmDTPlatform'), ('driver', 'GopFramebuffer'),
                     ('kit', 'ArmSmmu4K'), ('kit', 'AdrenoFirmware'), ('kit', 'AdrenoPM4')]
        extra = ','.join("'--local-module'," + repr(kind + ':' + module + '=') +
            "+str(U.parent/'tools/gts-upstream200/" + module + "')" for kind, module in overrides)
        extra += ",'--local-module','soc:sm8550='+str(U.parent/'tools/gts-upstream200/sm8550')"
        assert text.count(point) == 1
        text = text.replace(point, extra + ',' + point)
    (workspace / f'work/{name}200.py').write_text(text)
shutil.copyfile(workspace / 'work/gts-runtime200.py', board / 'scripts/gts-runtime200.py')
print('Staged200 all upstream native GPU/CPU/display/dependency overrides and resolved Samsung SMP startup merge', flush=True)
