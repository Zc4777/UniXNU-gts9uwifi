from pathlib import Path
import struct
import subprocess

path = Path.home() / 'unixnu-work/tools/mnt-systemos-v47/root/sbin/launchd'
data = path.read_bytes()
segments = []
sections = {}
at = 32
for _ in range(struct.unpack_from('<I', data, 16)[0]):
    cmd, size = struct.unpack_from('<II', data, at)
    if cmd == 0x19:
        _, vm, vmsize, offset, length, _, _, nsections, _ = struct.unpack_from('<16s4Q4I', data, at + 8)
        segments.append((vm, offset, length))
        for index in range(nsections):
            sec = at + 72 + 80 * index
            name, seg, address, length, offset = struct.unpack_from('<16s16sQQI', data, sec)
            sections[(seg.rstrip(b'\0'), name.rstrip(b'\0'))] = (address, offset, length)
    at += size

def off(address):
    return next(offset + address - vm for vm, offset, length in segments if vm <= address < vm + length)

def string(address):
    try:
        offset = off(address)
        return data[offset:data.index(0, offset)].decode()
    except (StopIteration, ValueError, UnicodeDecodeError):
        return ''

textva, textoff, textsize = sections[(b'__TEXT', b'__text')]
targetoff = data.index(b'No service cache\0')
target = next(vm + targetoff - offset for vm, offset, length in segments if offset <= targetoff < offset + length)
print('target', hex(target))
windows = []
for index in range(0, textsize, 4):
    pc = textva + index
    word = struct.unpack_from('<I', data, textoff + index)[0]
    if word & 0x9f000000 != 0x90000000:
        continue
    reg = word & 31
    immediate = ((word >> 5 & 0x7ffff) << 2) | (word >> 29 & 3)
    if immediate & 1 << 20:
        immediate -= 1 << 21
    page = (pc & ~4095) + immediate * 4096
    for delta in range(4, 28, 4):
        addition = struct.unpack_from('<I', data, textoff + index + delta)[0]
        if addition & 0xffc00000 == 0x91000000 and addition >> 5 & 31 == reg:
            address = page + (addition >> 10 & 4095)
            if address == target:
                windows.append((pc - 112, 240))
                print('xref', hex(pc), hex(pc + delta))
for address, size in windows:
    raw = data[off(address):off(address) + size]
    output = subprocess.check_output(['llvm-mc', '-triple=aarch64', '-disassemble', '--print-imm-hex'],
        input='\n'.join(' '.join(hex(byte) for byte in raw[at:at+4]) for at in range(0, len(raw), 4)), text=True)
    instructions = [line for line in output.splitlines() if line.strip() and not line.strip().startswith('.')]
    for index, instruction in enumerate(instructions):
        print(hex(address + index * 4), instruction)
