#!/usr/bin/env python3
from pathlib import Path
import subprocess,json,hashlib,struct,shutil,sys
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'build/gts-desktop144';OUT.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(ROOT/'kits/XnuPrelink'));from native_prelink import macho,backed_offset
def run(args,**kw):return subprocess.check_output([str(v) for v in args],**kw)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
original=ROOT/'refer/Adreno740/NativeAdrenoAccelerator.cpp';header=ROOT/'kits/gts9uwifi/OriginalAcceleratorABI.h'
source=OUT/'NativeAdrenoAccelerator.cpp';source.write_text(original.read_text().replace('../AdrenoMetal/OriginalAcceleratorABI.h','OriginalAcceleratorABI.h')+'\n__asm__(".globl _gts_accelerator_static_init144\\n.set _gts_accelerator_static_init144, __GLOBAL__sub_I_NativeAdrenoAccelerator.cpp");\n');shutil.copyfile(header,OUT/header.name)
planPath=ROOT/'scripts/data/ioaccelerator-base-abi.json';plan=json.loads(planPath.read_text());assert plan['instance_bytes']==136 and plan['virtual_entries']==168 and not plan['operational_overrides']
reference=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-11/f-tab-s9-ultra-wifi/work/gpu-scanout-v143/kernel/kernel.original.macho');raw=reference.read_bytes();image=macho(raw)
for address,h in plan['original_entry_sha256'].items():
 at=backed_offset(image['segments'],int(address,16),32,len(raw));assert hashlib.sha256(raw[at:at+32]).hexdigest()==h
record=json.loads((ROOT/'build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/iokit/DEVELOPMENT/IOPlatformExpert.cpo.json').read_text().strip().rstrip(','))
def compile(src,obj):
 args=record['arguments'];cmd=[];i=0
 while i<len(args):
  v=args[i]
  if v==record['file']:cmd.append(str(src))
  elif v in ['-o','-MF','-MT','-MJ']:
   if v=='-o':cmd+=['-o',str(obj)]
   i+=1
  elif v=='-Xclang' and args[i+1].startswith('-W'):i+=1
  elif not v.startswith('-W') and v not in ['-MD','-MP']:cmd.append(v)
  i+=1
 cmd+=['-mgeneral-regs-only','-Wall','-Wextra','-Werror','-Wno-unused-parameter','-Wno-unnecessary-virtual-specifier','-Wno-c99-designator','-Wno-reorder-init-list','-Wno-deprecated-enum-enum-conversion','-Wno-overloaded-virtual','-Wno-missing-designated-field-initializers','-I',str(OUT),'-I',str(ROOT/'.cache/xnu-work/osfmk')]
 run(cmd,cwd=record['directory'])
obj=OUT/'NativeAdrenoAccelerator.o';compile(source,obj);board=ROOT/'kits/gts9uwifi/GtsDesktopPublish144.cpp';compile(board,OUT/'GtsDesktopPublish144.o')
bindings={'__ZN15IOAcceleratorESC2EPK11OSMetaClass':int(plan['protected_compatible_constructor_aliases'][0],16),'__ZN15IOAcceleratorESD2Ev':int(plan['nondeleting_destructor'],16),'__ZN15IOAcceleratorES10gMetaClassE':int(plan['metaclass'],16)}
(OUT/'original-bindings.S').write_text(''.join(f'.globl {n}\n.set {n}, {v:#x}\n' for n,v in bindings.items()));run(['xcrun','clang','-target','arm64-apple-ios17.0','-c',OUT/'original-bindings.S','-o',OUT/'original-bindings.o'])
late=OUT/'NativeAdrenoAccelerator.late.o';run(['llvm-objcopy','--remove-section=__DATA,__mod_init_func',obj,late])
def code(p):
 b=p.read_bytes();s=next(s for seg in macho(b)['segments'] for s in seg['sections'] if s['name']=='__text');return b[s['fileoff']:s['fileoff']+s['size']]
assert code(obj)==code(late)
(OUT/'build-report.json').write_text(json.dumps(dict(passed=True,hardware=False,source_sha256={str(p.relative_to(ROOT)):sha(p) for p in [original,header,board,ROOT/'kits/gts9uwifi/GtsDesktopPolicy144.h',ROOT/'scripts/gts-desktop-compat144.py',Path(__file__)]},generated_source_sha256=sha(source),original_abi_plan_sha256=sha(planPath),original_constructor_hashes_verified=True,original_instructions_modified=False,bindings=bindings,objects=[str(p.relative_to(ROOT)) for p in [late,OUT/'original-bindings.o',OUT/'GtsDesktopPublish144.o']]),indent=2)+'\n');print('Desktop144 actual IOAcceleratorES original32-byte entry hashes and late class build passed')
