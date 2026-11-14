#!/usr/bin/env python3
"""Defer the selected official fixture's metadata registration; do not change its behavior."""
from pathlib import Path
import subprocess,json,shutil,hashlib,sys
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'build/apple-key-store-state';source=ROOT/'drivers/AppleKeyStoreState/NativeKeyStoreEvents.cpp';wrapped=OUT/'NativeKeyStoreEvents.cpp'
original=source.read_text();wrapped.write_text(original+'\n__asm__(".globl _gts_dev_keystore_static_init60\\n.set _gts_dev_keystore_static_init60, __GLOBAL__sub_I_NativeKeyStoreEvents.cpp");\n')
cmd=json.loads((OUT/'compile-command.json').read_text());target=OUT/'NativeKeyStoreEvents.o';cmd=[str(wrapped) if str(x)==str(source) else x for x in cmd];cmd+=['-mgeneral-regs-only','-Wno-missing-designated-field-initializers']
r=json.loads((ROOT/'build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/iokit/DEVELOPMENT/IOPlatformExpert.cpo.json').read_text().strip().rstrip(','));subprocess.run(cmd,cwd=r['directory'],check=True)
sys.path.insert(0,str(ROOT/'kits/XnuPrelink'));from native_prelink import macho
late=OUT/'NativeKeyStoreEvents.late.o';subprocess.run([shutil.which('llvm-objcopy'),'--remove-section=__DATA,__mod_init_func',target,late],check=True)
def code(raw):
 m=macho(raw);s=next(s for g in m['segments'] for s in g['sections'] if s['name']=='__text');return raw[s['fileoff']:s['fileoff']+s['size']]
assert code(target.read_bytes())==code(late.read_bytes());assert all(s['name']!='__mod_init_func' for g in macho(late.read_bytes())['segments'] for s in g['sections']);archive=OUT/'libAppleKeyStoreState.a';archive.unlink();subprocess.run(['xcrun','ar','rcs',archive,late],check=True)
(OUT/'development-build.json').write_text(json.dumps(dict(original_source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),wrapped_source_sha256=hashlib.sha256(wrapped.read_bytes()).hexdigest(),archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),deferred_registration=True,keys_available=False,passcode_protection=False),indent=2)+'\n');print('PASS official development keystore compiled; only own metadata initialization deferred, key operations remain unsupported')
