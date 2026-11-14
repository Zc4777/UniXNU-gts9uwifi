#!/usr/bin/env python3
"""Paint one ordered bar per call inside a function, so a screen photo says how
far the kernel got inside it.

The entry-probe tool answers one yes/no per flash, and vm_mem_bootstrap holds
eight calls that each change what the kernel has. This tool branches every call
site of a chosen set of callees to a cave that paints a white bar (a ladder from
the top of the frame buffer) and then runs the original call. The lowest gap in
the ladder is the call the kernel died in; a full ladder means it got past all
of them.

The frame buffer is at 0xB8000000, which is outside the kernel's linear map (the
boot window is 0xBF400000 + 320 MiB), so a direct store would fault. The cave
therefore asks the kernel to map it: ml_io_map_unmappable() takes the early path
(virtual_space_start, set by arm_vm_init's pmap_bootstrap, guarded by the
pre-allocated page tables) before STARTUP_SUB_KMEM and the kernel map after it.
Each cave maps only the two MiB that hold the ladder and leaks the mapping,
which is what a diagnostic wants.

usage:
    python patch-kernel-step-bars.py KERNEL                       # vm_mem_bootstrap
    python patch-kernel-step-bars.py KERNEL --dry-run
    python patch-kernel-step-bars.py KERNEL --in _kernel_bootstrap --only _vm_mem_bootstrap
"""
import argparse
import importlib.util
import struct
import tempfile
from pathlib import Path

TREE = Path(__file__).resolve().parents[1]
TOOL = TREE / 'scripts/patch-xnu-entry-probe.py'

# The calls of vm_mem_bootstrap in source order, with the name the report uses.
DEFAULT_STEPS = [
    ('_vm_page_bootstrap', 'vm_page_bootstrap'),
    ('_zone_bootstrap', 'zone_bootstrap'),
    ('_vm_object_bootstrap', 'vm_object_bootstrap'),
    ('_vm_retire_boot_pages', 'vm_retire_boot_pages'),
    ('_vm_map_init', 'vm_map_init'),
    ('_kmem_init', 'kmem_init'),
    ('_kernel_startup_initialize_upto', 'startup(kmem)'),
    ('_vm_fault_init', 'vm_fault_init'),
    ('_kernel_startup_initialize_upto', 'startup(zalloc)'),
    ('_kprintf', 'kprintf(iomd ownership)'),
]

FB_BASE = 0xB8000000     # cont_splash_region (DarwinBoot prints the same base)
FB_ROWBYTES = 11840      # 2960 * 4, rounded up by the GOP
FB_MAP_BYTES = 0x200000  # the ladder lives in the first two MiB
BAR_TOP = 8              # first bar's top row
BAR_PITCH = 16           # rows between bar tops
BAR_ROWS = 12            # bar thickness
VM_WIMG_IO = 7           # memory_types.h: coherent | not cacheable | guarded


def load_tool():
    spec = importlib.util.spec_from_file_location('entry_probe', TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def mov_imm(reg, value):
    """movz/movk sequence for a 64-bit constant, as assembly text lines."""
    value &= (1 << 64) - 1
    out = [f'  movz {reg}, #{value & 0xFFFF}']
    for shift in (16, 32, 48):
        part = (value >> shift) & 0xFFFF
        if part:
            out.append(f'  movk {reg}, #{part}, lsl #{shift}')
    return out


def cave_source(rows_at, target, ret):
    """One cave: map the frame buffer, paint this bar, restore, run the call."""
    lines = [
        '.text',
        '.global _start',
        '_start:',
        '  sub  sp, sp, #0x40',
        '  stp  x0, x1, [sp, #0x00]',
        '  stp  x2, x3, [sp, #0x10]',
        '  stp  x4, x5, [sp, #0x20]',
        '  stp  x6, x7, [sp, #0x30]',
    ]
    lines += mov_imm('x0', FB_BASE)
    lines += mov_imm('x1', FB_MAP_BYTES)
    lines += [f'  mov  w2, #{VM_WIMG_IO}', '  bl   io_map', '  cbz  x0, 9f']
    lines += mov_imm('x3', rows_at)
    lines += mov_imm('x4', FB_ROWBYTES)
    lines += ['  mul  x4, x3, x4', '  add  x0, x0, x4']
    lines += mov_imm('x5', BAR_ROWS * FB_ROWBYTES)
    lines += [
        '  mov  w6, #0xffff',
        '  movk w6, #0xffff, lsl #16',
        '1:',
        '  stp  w6, w6, [x0], #8',
        '  subs x5, x5, #8',
        '  b.hi 1b',
        '  dsb  sy',
        '9:',
        '  ldp  x0, x1, [sp, #0x00]',
        '  ldp  x2, x3, [sp, #0x10]',
        '  ldp  x4, x5, [sp, #0x20]',
        '  ldp  x6, x7, [sp, #0x30]',
        '  add  sp, sp, #0x40',
    ]
    lines += mov_imm('x16', ret)
    lines += ['  mov  x30, x16', '  b    target', '.ltorg']
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('kernel', type=Path)
    parser.add_argument('--in', dest='function', default='_vm_mem_bootstrap')
    parser.add_argument('--only', action='append', default=[],
                        help='restrict the bars to these callees, in call order (repeatable)')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()

    tool = load_tool()
    data = bytearray(args.kernel.read_bytes())
    tool.load_segments(data)
    names = tool.rebase(args.kernel, data)

    io_map = names.get('_ml_io_map_unmappable')
    if io_map is None:
        raise SystemExit('the kernel has no _ml_io_map_unmappable symbol')

    symbols = tool.kernel_symbols(args.kernel)
    low, high = tool.function_range(symbols, args.function)
    labels = {symbol: label for symbol, label in DEFAULT_STEPS
              if not args.only or symbol in args.only or label in args.only}

    sites = []
    for va in range(low, high, 4):
        word = struct.unpack_from('<I', data, tool.file_offset(va))[0]
        if word >> 26 != 0b100101:                     # bl
            continue
        delta = word & 0x3FFFFFF
        delta -= (1 << 26) if delta & (1 << 25) else 0
        target = va + delta * 4
        if symbols.get(target) in labels:
            sites.append((va, target, symbols[target]))
    if not sites:
        raise SystemExit(f'{args.function} has no calls to the requested callees')
    if args.only and len(sites) != len(args.only):
        raise SystemExit(f'asked for {len(args.only)} bars, found {len(sites)} matching call sites: '
                         + ', '.join(f'{symbols[t]}@{s:#x}' for s, t, _ in sites))

    cave_start = max(tool.CAVES.values()) + tool.CAVE_SIZE
    if any(data[tool.file_offset(cave_start):tool.file_offset(cave_start) + 0x40]):
        raise SystemExit(f'padding at {cave_start:#x} is not empty; patch a pristine kernel')

    print(f'{args.function}: {low:#x}..{high:#x}, {len(sites)} bar(s), '
          f'fb {FB_BASE:#x} via {io_map:#x}')
    plan = []
    cursor = cave_start
    with tempfile.TemporaryDirectory() as tmp:
        for index, (site, target, symbol) in enumerate(sites):
            rows_at = BAR_TOP + index * BAR_PITCH
            work = Path(tmp) / f'cave{index}'
            work.mkdir()
            blob = tool.assemble(cave_source(rows_at, target, site + 4), cursor,
                                 {'target': target, 'io_map': io_map}, work)
            blob += b'\x00' * (-len(blob) % 16)
            plan.append((index, site, target, symbol, cursor, len(blob), rows_at))
            cursor += len(blob)
    if cursor > tool.PANIC_CAVE_END:
        raise SystemExit(f'bars end at {cursor:#x}, the padding ends at {tool.PANIC_CAVE_END:#x}')

    for index, site, target, symbol, cave, size, rows_at in plan:
        print(f'  bar {index}: {symbol:<32} site {site:#x} -> cave {cave:#x} '
              f'({size:#x} B), rows {rows_at}..{rows_at + BAR_ROWS}')
    if args.dry_run:
        return

    with tempfile.TemporaryDirectory() as tmp:
        for index, site, target, symbol, cave, size, rows_at in plan:
            work = Path(tmp) / f'cave{index}'
            work.mkdir()
            blob = tool.assemble(cave_source(rows_at, target, site + 4), cave,
                                 {'target': target, 'io_map': io_map}, work)
            if len(blob) > size:
                raise SystemExit(f'bar {index} grew from {size:#x} to {len(blob):#x}')
            start = tool.file_offset(cave)
            if any(data[start:start + len(blob)]):
                raise SystemExit(f'padding at {cave:#x} is not empty')
            data[start:start + len(blob)] = blob
            struct.pack_into('<I', data, tool.file_offset(site), tool.branch(site, cave))

    args.kernel.write_bytes(data)
    print(f'patched {args.kernel.name}: {len(plan)} bar(s) in the padding at {cave_start:#x}')


if __name__ == '__main__':
    main()
