#!/usr/bin/env python3
"""Reset the tablet when execution reaches one instruction, to bisect inside a
function that has no call sites to hook.

The entry-probe tool can only hook calls (and the fixed MMU-on instruction).
arm_vm_init has no calls in its tail, which is where the kernel currently dies,
so this tool patches an arbitrary instruction address with a branch to a cave
that performs the same PSCI reset the probe uses.

usage:
    python patch-kernel-reset-at.py KERNEL --at-mmu                 # sanity: resets
    python patch-kernel-reset-at.py KERNEL --at-va 0xfffffff0074163a0
    python patch-kernel-reset-at.py KERNEL --at-mmu-offset 0x100    # relative to MMU-on
"""
import argparse
import importlib.util
import struct
import tempfile
from pathlib import Path

TREE = Path(__file__).resolve().parents[1]
TOOL = TREE / 'scripts/patch-xnu-entry-probe.py'


def load_tool():
    spec = importlib.util.spec_from_file_location('entry_probe', TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('kernel', type=Path)
    parser.add_argument('--at-va', type=lambda v: int(v, 0))
    parser.add_argument('--at-mmu', action='store_true')
    parser.add_argument('--at-mmu-offset', type=lambda v: int(v, 0))
    parser.add_argument('--cave-slot', type=int, default=1)
    args = parser.parse_args()

    tool = load_tool()
    data = bytearray(args.kernel.read_bytes())
    tool.load_segments(data)
    tool.rebase(args.kernel, data)

    if args.at_mmu:
        target = tool.AFTER_MMU_VA
    elif args.at_mmu_offset is not None:
        target = tool.AFTER_MMU_VA + args.at_mmu_offset
    elif args.at_va is not None:
        target = args.at_va
    else:
        raise SystemExit('give --at-mmu, --at-mmu-offset or --at-va')

    cave = tool.CAVES[args.cave_slot]
    if any(data[tool.file_offset(cave):tool.file_offset(cave) + tool.CAVE_SIZE]):
        raise SystemExit(f'cave slot {args.cave_slot} at {cave:#x} is not empty; '
                         f'patch a pristine kernel')
    original = struct.unpack_from('<I', data, tool.file_offset(target))[0]
    if original in (0, 0xFFFFFFFF):
        raise SystemExit(f'{target:#x} holds {original:#010x}; not code')

    source = tool.SOURCES[3].format(ticks=0)     # the probe's own PSCI reset, no delay
    with tempfile.TemporaryDirectory() as tmp:
        code = tool.assemble(source, cave, {}, Path(tmp))
    if len(code) > tool.CAVE_SIZE:
        raise SystemExit(f'reset cave is {len(code)} bytes, limit {tool.CAVE_SIZE}')

    data[tool.file_offset(cave):tool.file_offset(cave) + len(code)] = code
    struct.pack_into('<I', data, tool.file_offset(target), tool.branch(target, cave))
    args.kernel.write_bytes(data)
    print(f'patched {args.kernel.name}: reset when execution reaches {target:#x} '
          f'(was {original:#010x}; cave {cave:#x}, {len(code)} bytes)')


if __name__ == '__main__':
    main()
