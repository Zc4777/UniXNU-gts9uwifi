from pathlib import Path
import struct
import subprocess

workspace = Path(__file__).resolve().parents[1]
setup = (workspace / 'work/analyze-wifi191.py').read_text().split("symbols = context['symbols']", 1)[0]
exec(compile(setup, 'mg-context191', 'exec'))
reverse = {value: name for name, values in context['symbols'].items() for value in values}
for address, count in ((0x1a021e95c, 400), (0x1a0228284, 384)):
    raw = context['read'](address, count)
    instructions = subprocess.check_output(['llvm-mc', '-triple=aarch64', '-disassemble', '--print-imm-hex'],
        input='\n'.join(' '.join(hex(byte) for byte in raw[at:at + 4]) for at in range(0, len(raw), 4)), text=True)
    lines = [line for line in instructions.splitlines() if line.strip() and not line.strip().startswith('.')]
    print('FUNCTION', hex(address))
    for index, line in enumerate(lines):
        pc = address + index * 4
        word = struct.unpack_from('<I', raw, index * 4)[0]
        note = ''
        if word & 0x7c000000 == 0x14000000:
            immediate = word & 0x3ffffff
            if immediate & (1 << 25): immediate -= 1 << 26
            target = pc + immediate * 4
            note = f' -> {target:x} {reverse.get(target, "")}'
        if word & 0x9f000000 == 0x90000000:
            try:
                pointer = context['pair'](pc, word & 31)
                try:
                    value = context['cfstring'](pointer)
                except SystemExit:
                    value = repr(context['read'](pointer, 100).split(b'\0', 1)[0])
                note = f' -> {pointer:x} {value}'
            except SystemExit:
                pass
        print(f'{pc:x} {line}{note}')
