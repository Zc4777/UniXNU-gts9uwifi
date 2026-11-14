#!/usr/bin/env python3
"""Preflight for the gts9uwifi firmware step.

The Mu-Silicium platform package, the device config and the vendor DXE set all have to agree
before an FD is worth flashing.  This checks the files the driver will read, that the DSC
carries the UniXNU modules, and that the vendor DXE set is the one the FDF names.

The UniXNU driver runs preflight scripts from the assembled build tree:
    python3 <tree>/scripts/check-gts9uwifi.py        (cwd = <tree>)
so the Mu-Silicium checkout is located by probing, not by assuming the cwd.
"""
import os
import re
import sys

PKG = "Platforms/Samsung/gts9uwifiPkg"

CHECKS = [
    (f"{PKG}/gts9uwifi.dsc", "device DSC"),
    (f"{PKG}/gts9uwifi.fdf", "device FDF"),
    (f"{PKG}/gts9uwifi.dec", "package declaration"),
    (f"{PKG}/DeviceBuild.py", "stuart build description"),
    (f"{PKG}/Include/APRIORI.inc", "DXE dispatch order"),
    (f"{PKG}/Include/DXE.inc", "DXE driver list"),
    (f"{PKG}/Include/RAW.inc", "raw firmware blobs"),
    (f"{PKG}/Library/MemoryMapLib/MemoryMapLib.c", "memory map"),
    (f"{PKG}/Library/ConfigurationMapLib/ConfigurationMapLib.c", "configuration map"),
    ("Resources/Configs/gts9uwifi.toml", "boot shim / FD / boot image parameters"),
]

# The modules that make the firmware a UniXNU boot chain rather than a bare Mu-Silicium build.
UNIXNU_MODULES = [
    "UniXNUPkg/Application/UniXNU/UniXNU.inf",
    "UniXNUPkg/Driver/UniXNUDxe/UniXNUDxe.inf",
    "UniXNUPkg/Driver/UniXNURamDiskDxe/UniXNURamDiskDxe.inf",
    "DarwinBootPkg/Driver/DarwinBoot.inf",
]

# The 14.6" AMOLED. A wrong value here is a skewed console, not a brick, but it hides every
# later symptom, so it is checked rather than noticed.
FRAMEBUFFER = (2960, 1848)


def find_uefi():
    """Return the Mu-Silicium checkout, or None when it cannot be located."""
    candidates = []
    env = os.environ.get("UNIXNU_UEFI")
    if env:
        candidates.append(env)
    candidates.append(os.getcwd())
    here = os.path.dirname(os.path.abspath(__file__))
    for rel in ("..", "../..", "../../.."):
        candidates.append(os.path.normpath(os.path.join(here, rel)))
    # the tree keeps .cache/firmware pointing at the device repository
    cache = os.path.join(here, "..", ".cache", "firmware")
    if os.path.isdir(cache):
        candidates.append(os.path.normpath(os.path.join(cache, "..", "..")))
    for maybe in candidates:
        if maybe and os.path.isfile(os.path.join(maybe, PKG, "gts9uwifi.dsc")):
            return maybe
    return None


def main():
    uefi = find_uefi()
    if uefi is None:
        print("gts9uwifi preflight: skipped, no Mu-Silicium checkout with gts9uwifiPkg found "
              "(pass --uefi / set UNIXNU_UEFI)", file=sys.stderr)
        return 0

    print(f"gts9uwifi preflight: uefi checkout {uefi}")
    ok = True
    for path, why in CHECKS:
        if not os.path.exists(os.path.join(uefi, path)):
            print(f"gts9uwifi preflight: missing {why}: {path}", file=sys.stderr)
            ok = False
    if not ok:
        return 1

    def read(path):
        return open(os.path.join(uefi, path), encoding="utf-8", errors="replace").read()

    config = read("Resources/Configs/gts9uwifi.toml")
    for key in ("[boot_shim]", "[uefi_fd]", "[boot_image]"):
        if key not in config:
            print(f"gts9uwifi preflight: Resources/Configs/gts9uwifi.toml has no {key} section",
                  file=sys.stderr)
            ok = False

    dsc = read(f"{PKG}/gts9uwifi.dsc")
    if "UNIXNU_PAYLOAD" not in dsc:
        print("gts9uwifi preflight: the DSC has no UNIXNU_PAYLOAD guard, the FD would not "
              "contain UniXNU/DarwinBoot", file=sys.stderr)
        ok = False
    for module in UNIXNU_MODULES:
        if module not in dsc:
            print(f"gts9uwifi preflight: the DSC does not list {module}", file=sys.stderr)
            ok = False
        if module not in read(f"{PKG}/gts9uwifi.fdf"):
            print(f"gts9uwifi preflight: the FDF does not pack {module}", file=sys.stderr)
            ok = False

    width = re.search(r"PcdFrameBufferWidth\|(\d+)", dsc)
    height = re.search(r"PcdFrameBufferHeight\|(\d+)", dsc)
    if not width or not height or (int(width.group(1)), int(height.group(1))) != FRAMEBUFFER:
        got = (width.group(1) if width else "?", height.group(1) if height else "?")
        print(f"gts9uwifi preflight: framebuffer is {got[0]}x{got[1]}, the panel is "
              f"{FRAMEBUFFER[0]}x{FRAMEBUFFER[1]}", file=sys.stderr)
        ok = False

    fdf = read(f"{PKG}/gts9uwifi.fdf")
    # The vendor DXE set is whatever the DXE list points at; the package ships
    # no macro for it so the FDF stays a plain EDK II description.
    vendor = re.search(r"Binaries/([A-Za-z0-9_.-]+)/QcomPkg",
                       read(f"{PKG}/Include/APRIORI.inc") + read(f"{PKG}/Include/DXE.inc") + fdf)
    if not vendor:
        print("gts9uwifi preflight: no Binaries/<device>/ reference in APRIORI.inc or the FDF",
              file=sys.stderr)
        ok = False
    else:
        name = vendor.group(1)
        if not os.path.isdir(os.path.join(uefi, "Binaries", name)):
            print(f"gts9uwifi preflight: Binaries/{name} is missing: every vendor DXE path "
                  f"resolves through it", file=sys.stderr)
            ok = False
        elif name != "gts9uwifi":
            print(f"gts9uwifi preflight: note: vendor DXE set is Binaries/{name}, not the "
                  f"SM-X910 dump; GTS9UWIFI_VENDOR_HW must stay 0", file=sys.stderr)
        source = os.path.join(uefi, f"Binaries/{name}/SOURCE.txt")
        if os.path.isfile(source) and "gts9wifi" in open(source, encoding="utf-8", errors="replace").read():
            print("gts9uwifi preflight: note: the vendor DXE set was seeded from "
                  "Binaries/gts9wifi (replace after dumping the SM-X910 abl)", file=sys.stderr)

    if ok:
        print("gts9uwifi preflight: ok")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
