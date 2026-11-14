from pathlib import Path
import struct,json,hashlib
C=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-12/f-tab-s9-ultra-wifi')
from pathlib import Path
import sys,subprocess,struct,hashlib,json
B=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-11/f-tab-s9-ultra-wifi');R=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-13/f-tab-s9-ultra-wifi-172-2/work/audio-path-v173');U=Path.home()/'unixnu-work/UniXNU';T=U/'out/gts9uwifi/ipados-17.7.11-21H461/gts9uwifi/tree'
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
emu.mem_map(0x200000,0x4000000);alloc=0x400000;finds=[];reads=[]
stock=(C/'work/x910-stock-audio/NON-HLOS.bin').read_bytes();geometry=38400*4096

def arg(n):return [emu.reg_read(UC_ARM64_REG_X0+i) for i in range(n)]
def hook(n,fn):
 if n in symbols:emu.hook_add(UC_HOOK_CODE,fn,begin=sym(n),end=sym(n))
def malloc(*unused):
 global alloc
 p=alloc;alloc+=0x10000;assert alloc<0x2000000;emu.mem_write(p,bytes(0x10000));ret(p)
def cstr(a):return bytes(emu.mem_read(a,256)).split(b'\0')[0].decode()
def find(*unused):
 name,lun,first,blocks=arg(4);finds.append(cstr(name));assert cstr(name)=='apnhlos'
 for ptr,fmt,v in [(lun,'<I',0),(first,'<Q',57712),(blocks,'<Q',38400)]:emu.mem_write(ptr,struct.pack(fmt,v))
 ret(1)
def disk(*unused):
 lun,lba,n,dest=arg(4);at=(lba-57712)*4096;size=n*4096
 assert lun==0 and 0<=at and 0<size<=256*4096 and at+size<=geometry
 reads.append((at,size));body=stock[at:at+size];body+=bytes(size-len(body));emu.mem_write(dest,body);ret(1)
def cmp(*unused):
 a,b,n=arg(3);x=bytes(emu.mem_read(a,n)).split(b'\0')[0];y=bytes(emu.mem_read(b,n)).split(b'\0')[0];ret((x>y)-(x<y))
def fmt(*unused):
 dest,size,form=arg(3);form=cstr(form);sp=emu.reg_read(UC_ARM64_REG_SP);stem=cstr(struct.unpack('<Q',emu.mem_read(sp,8))[0]);assert form in ['image/%s.b00','image/%s.b%02u']
 text=('image/'+stem+'.b00') if form.endswith('.b00') else ('image/'+stem+'.b%02u'%struct.unpack('<I',emu.mem_read(sp+8,4))[0])
 assert len(text)<size;emu.mem_write(dest,text.encode()+b'\0');ret(len(text))
for n in ['_IOMallocTypeImpl','_IOMalloc_internal','_kalloc_type_impl_external','_kalloc_type_var_impl_external']:hook(n,malloc)
for n in ['_IOFreeTypeImpl','_IOFreeData']:hook(n,lambda *u:ret())
hook('_native_ufs_part_find',find);hook('_native_ufs_part_read',disk);hook('_strncmp',cmp);hook('_snprintf',fmt)
hook('_bzero',lambda *u:(emu.mem_write(arg(2)[0],bytes(arg(2)[1])),ret()))
for n in ['_memmove','_memcpy']:hook(n,lambda *u:(emu.mem_write(arg(3)[0],bytes(emu.mem_read(arg(3)[1],arg(3)[2]))),ret(arg(1)[0])))
def run(n,a):
 emu.reg_write(UC_ARM64_REG_SP,0xffffffe5000ff000);emu.reg_write(UC_ARM64_REG_LR,0x100000)
 for i,x in enumerate(a):emu.reg_write(UC_ARM64_REG_X0+i,x)
 emu.emu_start(sym(n),0x100000,count=30000000);assert emu.reg_read(UC_ARM64_REG_PC)==0x100000,'Instruction limit';return emu.reg_read(UC_ARM64_REG_X0)
results=[];meta=json.loads((C/'work/x910-stock-audio/pas-input/manifest.json').read_text())
for name in ['adsp_dtb','adsp']:
 emu.mem_write(0x210000,('modem:'+name).encode()+b'\0');rc=run('_sheng_fw_open',[0x210000,0x220000,0x220008]);assert rc==0,(name,rc,finds)
 handle,size=struct.unpack('<QQ',emu.mem_read(0x220000,16));assert size==meta[name+'.mbn']['bytes'];digest=hashlib.sha256()
 for at in range(0,size,262144):
  n=min(262144,size-at);assert run('_sheng_fw_read',[handle,at,0x250000,n])==0;digest.update(bytes(emu.mem_read(0x250000,n)))
 assert digest.hexdigest()==meta[name+'.mbn']['sha256'];assert run('_sheng_fw_read',[handle,size,0x250000,1])!=0;run('_sheng_fw_close',[handle]);results.append(dict(name=name,bytes=size,sha256=digest.hexdigest()))
assert finds==['apnhlos']
(R/'tests/firmware173-arm64.json').write_text(json.dumps(dict(passed=True,hardware=False,kernel_sha256=hashlib.sha256(raw).hexdigest(),actual_final_ARM64=True,partition_bytes=geometry,read_calls=len(reads),max_read_end=max(a+b for a,b in reads),results=results,limits='Actual firmware open/read/close, FAT and split parser; controlled physical UFS peer returns original NON-HLOS bytes at exact PIT geometry; PAS/DSP runtime still pending'),indent=2)+'\n');print('PASS172 final ARM64 firmware reader at exact 150 MiB partition, complete two-image hashes and end-of-file refusal')
