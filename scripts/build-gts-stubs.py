#!/usr/bin/env python3
"""Build the board stubs the boot-diagnostic consumers need to link.

BootProgress.c takes the address of boot_process_* and boot_log_tick, which are
declared weak_import in the sheng kit; a Mach-O weak import cannot be addressed,
so the kernel link fails unless something defines them. Our device repository
does not carry BootLog.c / BootProcessProbe.c / BootReset.c, so kits/<kit>/
BootStubs.c defines them and this recipe archives the object.

Output: build/gts-stubs/libGtsStubs.a
"""
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build/gts-stubs"
OUT.mkdir(parents=True, exist_ok=True)

KIT = ROOT / "kits/gts9uwifi"
record = json.loads(
    (ROOT / "build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/osfmk/DEVELOPMENT/startup.o.json")
    .read_text().strip().rstrip(",")
)
source = KIT / "BootStubs.c"
obj = OUT / "BootStubs.o"

command = []
args = record["arguments"]
i = 0
while i < len(args):
    arg = args[i]
    if arg == record["file"]:
        command.append(str(source))
    elif arg in ("-o", "-MF", "-MT", "-MJ"):
        if arg == "-o":
            command += ["-o", str(obj)]
        i += 1
    elif arg == "-Xclang" and args[i + 1].startswith("-W"):
        i += 1
    elif not arg.startswith(("-W", "-DXNU_BOOT_PROGRESS=")):
        command.append(arg)
    i += 1
command += ["-mgeneral-regs-only", "-Wall", "-Wextra", "-Werror"]
subprocess.run(command, cwd=record["directory"], check=True, timeout=90)

objects = [obj]
for unit in ['BootProcessProbe', 'BootUiTraceProbe', 'GtsUiWait63', 'GtsSetupPolicy66']:
    unit_source = KIT / (unit + '.c')
    unit_obj = OUT / (unit + '.o')
    unit_command = [str(unit_source) if x == str(source) else str(unit_obj) if x == str(obj) else x for x in command]
    if unit == 'GtsSetupPolicy66':
        # File/VFS operations compile in the native BSD type universe.
        bsd = json.loads((ROOT/'build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/bsd/DEVELOPMENT/kern_exec.o.json').read_text().strip().rstrip(','))
        unit_command=[]; ba=bsd['arguments']; bi=0
        while bi < len(ba):
            x=ba[bi]
            if x==bsd['file']: unit_command.append(str(unit_source))
            elif x in ('-o','-MF','-MT','-MJ'):
                if x=='-o': unit_command += ['-o',str(unit_obj)]
                bi+=1
            elif x=='-Xclang' and ba[bi+1].startswith('-W'): bi+=1
            elif not x.startswith('-W'): unit_command.append(x)
            bi+=1
        unit_command += ['-mgeneral-regs-only','-Wall','-Wextra','-Werror']
    unit_command += ['-I', str(ROOT / '.cache/xnu-work/osfmk')]
    subprocess.run(unit_command, cwd=bsd['directory'] if unit == 'GtsSetupPolicy66' else record['directory'], check=True, timeout=90)
    objects.append(unit_obj)

archive = OUT / "libGtsStubs.a"
archive.unlink(missing_ok=True)
subprocess.run(["xcrun", "ar", "rcs", str(archive), *map(str, objects)], check=True, timeout=30)
print(f"gtss: {archive} ({archive.stat().st_size} bytes)")
