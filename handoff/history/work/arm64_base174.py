from pathlib import Path
import sys,subprocess,struct,hashlib,json
B=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-11/f-tab-s9-ultra-wifi');R=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-13/f-tab-s9-ultra-wifi-172-2/work/charge-only-v174');U=Path.home()/'unixnu-work/UniXNU';T=U/'out/gts9uwifi/ipados-17.7.11-21H461/gts9uwifi/tree'
sys.path[:0]=[str(B/'work/gmu-stagefix-v76/tools/python'),str(T/'kits/XnuPrelink')]
from unicorn import Uc,UC_ARCH_ARM64,UC_MODE_ARM,UC_HOOK_CODE
from unicorn.arm64_const import *
from native_prelink import macho
kernel=R/'firmware-final/payload-verified/EFI/UniXNU/Payloads/kernel.macho';raw=kernel.read_bytes();info=macho(raw)
native=T/'build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/mach.development.bcm2837.unstripped.noctf'
symbols={}
for row in subprocess.check_output(['llvm-nm','-an',native],text=True).splitlines():
 c=row.split()
 if len(c)==3 and c[1] in 'SsTtBbDd':symbols[c[2]]=int(c[0],16)
def sym(n):return symbols[n]
emu=Uc(UC_ARCH_ARM64,UC_MODE_ARM);ranges=[]
for seg in sorted(info['segments'],key=lambda s:s['va']):
 if not seg['size']:continue
 a=seg['va']&~4095;z=(seg['va']+seg['size']+4095)&~4095
 if ranges and a<=ranges[-1][1]:ranges[-1][1]=max(z,ranges[-1][1])
 else:ranges.append([a,z])
for a,z in ranges:emu.mem_map(a,z-a)
for seg in info['segments']:
 if seg['filesize']:emu.mem_write(seg['va'],raw[seg['fileoff']:seg['fileoff']+seg['filesize']])
emu.mem_map(0x100000,0x40000);emu.mem_map(0xffffffe500000000,0x100000)
emu.reg_write(UC_ARM64_REG_CPACR_EL1,3<<20)
def ret(v=0):emu.reg_write(UC_ARM64_REG_X0,v&((1<<64)-1));emu.reg_write(UC_ARM64_REG_PC,emu.reg_read(UC_ARM64_REG_LR))
def stop(*args):emu.emu_stop()
emu.hook_add(UC_HOOK_CODE,stop,begin=0x100000,end=0x100000)
emu.hook_add(UC_HOOK_CODE,lambda *args:ret(),begin=sym('_kprintf'),end=sym('_kprintf'))
def call(n,args):
 emu.reg_write(UC_ARM64_REG_SP,0xffffffe5000ff000);emu.reg_write(UC_ARM64_REG_LR,0x100000)
 for i,a in enumerate(args):emu.reg_write(UC_ARM64_REG_X0+i,a)
 emu.emu_start(sym(n),0x100000,count=1000000)
 assert emu.reg_read(UC_ARM64_REG_PC)==0x100000,'native call exceeded instruction bound'
 return emu.reg_read(UC_ARM64_REG_X0)

state={};writes=[];reads=[]

state={};writes=[];reads=[]
