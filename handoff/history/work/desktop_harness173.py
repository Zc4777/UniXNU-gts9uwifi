from pathlib import Path
import sys,struct,subprocess,hashlib,json,time
B=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-11/f-tab-s9-ultra-wifi');R=B/'work/gmu-stagefix-v76';sys.path.insert(0,str(R/'tools/python'))
from unicorn import Uc,UC_ARCH_ARM64,UC_MODE_ARM,UC_HOOK_CODE,UC_HOOK_MEM_WRITE,UC_HOOK_MEM_READ
from unicorn.arm64_const import *
U=Path.home()/'unixnu-work/UniXNU';T=U/'out/gts9uwifi/ipados-17.7.11-21H461/gts9uwifi/tree';sys.path.insert(0,str(T/'kits/XnuPrelink'));from native_prelink import macho,backed_offset
gx84='--gx84' in sys.argv
cold83='--cold83' in sys.argv or gx84
vote82='--vote82' in sys.argv or cold83
vote81='--vote81' in sys.argv or vote82
stage80='--stage80' in sys.argv or vote81
rpmh79='--rpmh79' in sys.argv or stage80
if rpmh79:sys.argv.append('--hfi78')
version='77' if '--v77' in sys.argv or '--hfi78' in sys.argv else '76' if '--v76' in sys.argv else '75';candidate='gpu-process-render-v112' if gx84 else 'gmu-coldstart-v83' if cold83 else 'gmu-rpmh-completion-v82' if vote82 else 'gmu-rpmh-vote-v81' if vote81 else 'gmu-rpmh-stage-v80' if stage80 else 'gmu-rpmh-v79' if rpmh79 else 'gmu-hfi-stopped-v78' if '--hfi78' in sys.argv else {'77':'gmu-fsr-format-v77','76':'gmu-stagefix-v76','75':'gmu-coherency-v75'}[version]
if version=='77' or '--baseline76' in sys.argv:R=B/'work/gmu-fsr-format-v77'
if '--hfi78' in sys.argv:R=B/'work/gmu-hfi-stopped-v78'
if rpmh79:R=B/'work/gmu-rpmh-v79'
if stage80:R=B/'work/gmu-rpmh-stage-v80'
if vote81:R=B/'work/gmu-rpmh-vote-v81'
if vote82 or '--baseline81' in sys.argv:R=B/'work/gmu-rpmh-completion-v82'
if cold83:R=B/'work/gmu-coldstart-v83'
if gx84:R=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-13/f-tab-s9-ultra-wifi-172-2/work/audio-path-v173')
fsrValue=int(next((v.split('=',1)[1] for v in sys.argv if v.startswith('--fsr=')),'0'),0)
native=B/'work/gmu-fsr-format-v77/backups/kernel.native.v76.macho' if '--baseline76' in sys.argv else T/'build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/mach.development.bcm2837.unstripped.noctf';kernel=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-13/f-tab-s9-ultra-wifi-172-2/work/audio-path-v173')/'firmware-final/payload-verified/EFI/UniXNU/Payloads/kernel.macho' if '--packed' in sys.argv else native;raw=kernel.read_bytes();info=macho(raw)
if '--baseline81' in sys.argv:native=B/'work/gmu-rpmh-vote-v81/kernel/kernel.original.macho'
nm=subprocess.check_output(['llvm-nm','-an',native],text=True);symbols={}
for line in nm.splitlines():
 cells=line.split()
 if len(cells)==3 and cells[1] in ['S','s','b','B','T','t','d','D']:symbols.setdefault(cells[2],[]).append(int(cells[0],16))
def sym(n):return symbols[n][0]
fw=(B/'work/gmu-startup-config-v74/firmware/vendor-files/firmware/gmu_gen70200.bin').read_bytes()
for address in symbols['__ZL16gtsGmuFirmware74']:
 at=backed_offset(info['segments'],address,len(fw),len(raw));assert raw[at:at+len(fw)]==fw;print('original firmware valid at',hex(address))
emu=Uc(UC_ARCH_ARM64,UC_MODE_ARM);ranges=[]
for s in sorted(info['segments'],key=lambda s:s['va']):
 if not s['size']:continue
 start=s['va']&~4095;end=(s['va']+s['size']+4095)&~4095
 assert end-start<0x20000000,(s['name'],s['size'])
 if ranges and start<=ranges[-1][1]:ranges[-1][1]=max(end,ranges[-1][1])
 else:ranges.append([start,end])
for start,end in ranges:emu.mem_map(start,end-start)
for s in info['segments']:
 if s['filesize']:emu.mem_write(s['va'],raw[s['fileoff']:s['fileoff']+s['filesize']])
heap=0xffffffe600000000 if '--high' in sys.argv else 0x30000000
stack=0xffffffe500000000 if '--high' in sys.argv else 0x2000000
emu.mem_map(0x100000,0x30000);emu.mem_map(stack,0x100000);emu.mem_map(heap,0x1100000)
emu.reg_write(UC_ARM64_REG_CPACR_EL1,3<<20)
coldCommands=[];coldResetWrites=[];gxGpuReads=[];gxOobWrites=[]
if cold83:
 emu.mem_map(0x40000000,0x200000)
 coldPhysical=[0x3d6a000,0x3d50000,0xb280000,0x3d00000,0x3d9e000,0x3da0000]
 for i in range(6):
  emu.mem_write(0x102400+i*0x40,struct.pack('<Q',0x103000));emu.mem_write(0x102420+i*0x40,struct.pack('<Q',0x103100))
 core=0x40000000;smmu=0x40140000
 emu.mem_write(core+0x14000,struct.pack('<I',1))
 if gx84:emu.mem_write(core+0x14340,struct.pack('<I',3));emu.mem_write(core+0x14648,struct.pack('<I',1))
 for o,val in [(0x48,0),(0x808,0x80000005),(0xc08,1),(0x21000,0x167),(0x21058,fsrValue)]:emu.mem_write(smmu+o,struct.pack('<I',val))
sizes=[0xffc000,0x4000,0x7000,0x4000,0x4000];iovas=[0x4000,0x60000000,0x60400000,0x60004000,0x60008000];views=[];at=heap;physical=0x900000000
for size,iova in zip(sizes,iovas):views.append((at,physical,size,iova));at+=size;physical+=size
vblob=b''.join(struct.pack('<4Q',*v) for v in views);logs=[];results={}
def ret(value=0):emu.reg_write(UC_ARM64_REG_X0,value);emu.reg_write(UC_ARM64_REG_PC,emu.reg_read(UC_ARM64_REG_LR))
def export(uc,pc,size,data):uc.mem_write(uc.reg_read(UC_ARM64_REG_X0),vblob);ret()
def payloads(uc,pc,size,data):uc.mem_write(uc.reg_read(UC_ARM64_REG_X0),b''.join(struct.pack('<3Q',v[1],v[2],v[3]) for v in views));ret()
def bzero(uc,pc,size,data):uc.mem_write(uc.reg_read(UC_ARM64_REG_X0),bytes(uc.reg_read(UC_ARM64_REG_X1)));ret()
def memcpy(uc,pc,size,data):dest=uc.reg_read(UC_ARM64_REG_X0);uc.mem_write(dest,bytes(uc.mem_read(uc.reg_read(UC_ARM64_REG_X1),uc.reg_read(UC_ARM64_REG_X2))));ret(dest)
def cstr(address):return bytes(emu.mem_read(address,512)).split(b'\0')[0].decode(errors='replace')
def printf(uc,pc,size,data):
 fmt=cstr(uc.reg_read(UC_ARM64_REG_X0));args=struct.unpack('<10Q',uc.mem_read(uc.reg_read(UC_ARM64_REG_SP),80));logs.append(dict(format=fmt,args=args));print(fmt.strip(),args[:6]);ret()
def withRange(uc,pc,size,data):
 physical=uc.reg_read(UC_ARM64_REG_X0)
 if cold83 and physical in coldPhysical:ret(0x102400+coldPhysical.index(physical)*0x40)
 else:ret(0x102200 if physical==0x17a20000 else 0x102000)
emu.mem_write(0x102000,struct.pack('<Q',0x103000));emu.mem_write(0x103000+0xe8,struct.pack('<Q',0x104000));emu.mem_write(0x103000+0x28,struct.pack('<Q',0x104004))
emu.mem_write(0x102100,struct.pack('<Q',0x103100));emu.mem_write(0x103100+0x78,struct.pack('<Q',0x104008));emu.mem_write(0x107000+0x58,struct.pack('<I',fsrValue))
emu.mem_write(0x102200,struct.pack('<Q',0x103000));emu.mem_write(0x102300,struct.pack('<Q',0x103100))
def mapped(uc,pc,size,data):
 obj=uc.reg_read(UC_ARM64_REG_X0)
 ret(obj+0x20 if cold83 and 0x102400<=obj<0x102580 else 0x102300 if obj==0x102200 else 0x102100)
def mappedAddress(uc,pc,size,data):
 obj=uc.reg_read(UC_ARM64_REG_X0)
 ret(0x40000000+((obj-0x102420)//0x40)*0x40000 if cold83 and 0x102420<=obj<0x1025a0 else 0x108000 if obj==0x102300 else 0x107000)
if rpmh79:
 emu.mem_write(0x108000,struct.pack('<I',0x30000));emu.mem_write(0x10800c,struct.pack('<I',0x800c8104 if stage80 else (16<<27)|(7<<12)))
 if stage80:emu.mem_write(0x108d00,struct.pack('<I',1))
 for t in range(7):
  base=0x108000+0xd00+t*672
  emu.mem_write(base+0x28,struct.pack('<I',1))
def ignored(uc,pc,size,data):ret()
def stop(uc,pc,size,data):uc.emu_stop()
hooks=[(sym('_gts_gmu_cpu_payloads75'),export),(sym('_kprintf'),printf),(sym('__ZN14IODeviceMemory9withRangeEyy'),withRange),(0x104000,mapped),(0x104004,ignored),(0x104008,mappedAddress),(0x100000,stop)]
if '--real-guard' not in sys.argv:hooks.append((sym('__ZL18gtsSharedStopped'+version+'Pv'),ignored))
if version in ('76','77'):
 gfx=[0,52,56,60,64,80,128,144,192,224,256,320,384,416,432,0];mx=[0,16,64,128,192,256,320,384,416,480,0,0,0,0,0,0]
 emu.mem_write(0x106000,struct.pack('<16H',*gfx));emu.mem_write(0x106100,struct.pack('<16H',*mx))
 for offset,unit,width,vcd in [(0x106200,4200000,64,1),(0x106300,4200000,16,0),(0x106400,1,0,12)]:emu.mem_write(offset,struct.pack('<IHBB',unit,width,vcd,0))
 data=bytearray(168);struct.pack_into('<I',data,0,0)
 for offset,aux in [(8,0x106000),(24,0x106100),(40,0x106100)]:struct.pack_into('<QQ',data,offset,aux,32)
 for offset,address,aux in [(80,0x50004,0x106200),(104,0x50000,0x106300),(128,0x50068,0x106400)]:struct.pack_into('<I4xQQ',data,offset,address,aux,8)
 struct.pack_into('<I',data,152,0x50038);emu.mem_write(0x105000,bytes(data))
 def resources(uc,pc,size,data):ret(0x105000)
 hooks += [(sym('_gts_gmu_resources_inputs73'),resources),(sym('_NativeAdrenoGmuContextPayloads'),payloads)]
if stage80:
 def railAddresses(uc,pc,size,data):
  uc.mem_write(uc.reg_read(UC_ARM64_REG_X0),struct.pack('<I',0x30010));uc.mem_write(uc.reg_read(UC_ARM64_REG_X1),struct.pack('<I',0x30014));ret()
 hooks.append((sym('_gts_gmu_rail_addresses80'),railAddresses))
if vote81:
 clockTicks=[0]
 def absoluteTime(uc,pc,size,data):clockTicks[0]+=100000;ret(clockTicks[0])
 def toNanoseconds(uc,pc,size,data):uc.mem_write(uc.reg_read(UC_ARM64_REG_X1),struct.pack('<Q',uc.reg_read(UC_ARM64_REG_X0)));ret()
 hooks += [(sym('_mach_absolute_time'),absoluteTime),(sym('_absolutetime_to_nanoseconds'),toNanoseconds),(sym('_IODelay'),ignored)]
 def rpmhWrites(uc,access,address,size,value,data):
  if address==0x108000+0xd08:uc.mem_write(0x108d04,struct.pack('<I',struct.unpack('<I',uc.mem_read(0x108d04,4))[0]&~value))
  if address==0x108000+0x1264 and value==0x1010000 and '--no-rpmh-ack' not in sys.argv:
   uc.mem_write(0x108d04,struct.pack('<I',0 if '--masked-rpmh-irq' in sys.argv else 4));uc.mem_write(0x108000+0x1280,struct.pack('<I',0x10100));uc.mem_write(0x108000+0x1298,struct.pack('<I',0x10100))
  if cold83 and address==0x108000+0xfc4 and value==0x1010000 and '--no-bw-ack' not in sys.argv:
   uc.mem_write(0x108d04,struct.pack('<I',0 if '--masked-rpmh-irq' in sys.argv else 2))
   for c in range(4):uc.mem_write(0x108000+0xfe0+24*c,struct.pack('<I',0x10101))
 emu.hook_add(UC_HOOK_MEM_WRITE,rpmhWrites,begin=0x108000,end=0x117fff)
if cold83:
 def coldWrites(uc,access,address,size,value,data):
  if gx84 and address==core+0x14644:uc.mem_write(core+0x14648,struct.pack('<I',struct.unpack('<I',uc.mem_read(core+0x14648,4))[0]&~value))
  if gx84 and address==core+0x14650 and value==0x40000000:
   gxOobWrites.append(value);uc.mem_write(core+0x14648,struct.pack('<I',0x80000001))
   if '--no-gx-power' not in sys.argv:uc.mem_write(core+0x14340,struct.pack('<I',0))
  if address==core+0x14000:
   coldResetWrites.append(value)
   if value==0 and '--no-fw-ready' not in sys.argv:uc.mem_write(core+(0x1f81c*4-0x6a000),struct.pack('<I',0x100))
  if address==core+(0x1f986*4-0x6a000) and value==1:uc.mem_write(core+0x14600,struct.pack('<I',1))
  if address==core+(0x1f994*4-0x6a000) and value==1:
   shared=views[4][0];readAt=struct.unpack('<I',uc.mem_read(shared+16*4,4))[0];writeAt=struct.unpack('<I',uc.mem_read(shared+17*4,4))[0]
   header=struct.unpack('<I',uc.mem_read(shared+(1024+readAt)*4,4))[0];ids=[4,3,14,10]+([30] if gx84 else []);sizes=[59,160,2,1]+([4] if gx84 else [])
   assert len(coldCommands)<len(ids) and header&255==ids[len(coldCommands)] and (header>>8)&255==sizes[len(coldCommands)],hex(header)
   coldCommands.append(header);uc.mem_write(shared+16*4,struct.pack('<I',writeAt))
   if gx84 and header&255==30:
    assert list(struct.unpack('<3I',uc.mem_read(shared+(1024+readAt+1)*4,12)))==[1,1,1]
    if '--no-perf-ack' in sys.argv:return
   at=struct.unpack('<I',uc.mem_read(shared+29*4,4))[0];uc.mem_write(shared+(2048+at)*4,struct.pack('<4I',(3<<8)|126,header,0,0xfafafafa));uc.mem_write(shared+29*4,struct.pack('<I',(at+4)&1023))
 emu.hook_add(UC_HOOK_MEM_WRITE,coldWrites,begin=0x40000000,end=0x4017ffff)
 if gx84:
  def gxRead(uc,access,address,size,value,data):
   assert not (struct.unpack('<I',uc.mem_read(core+0x14340,4))[0]&3),'unsafe GPU read with GX off'
   gxGpuReads.append(address)
  emu.hook_add(UC_HOOK_MEM_READ,gxRead,begin=0x400c0000,end=0x400fffff)
if '--native-memory' not in sys.argv:hooks += [(sym('_bzero'),bzero),(sym('_memcpy'),memcpy)]
gpu85EntryCalls=[]
def gpu85Boundary(uc,pc,size,data):
 gpu85EntryCalls.append(uc.reg_read(UC_ARM64_REG_X0));ret()
hooks.append((sym('_gts_gpu_prepare87'),gpu85Boundary))
for address,fn in hooks:emu.hook_add(UC_HOOK_CODE,fn,begin=address,end=address)
# Inspect exact values at native SHA and parser return boundaries; no substitute implementations.
start=sym('_gts_gmu_shared_prepare'+version)
def shaReturn(uc,pc,size,data):
 digest=bytes(uc.mem_read(uc.reg_read(UC_ARM64_REG_X29)-0x80,32)).hex();results['sha']=digest;print('native ARM SHA',digest)
def parserReturn(uc,pc,size,data):
 sp=uc.reg_read(UC_ARM64_REG_SP);count=struct.unpack('<Q',uc.mem_read(sp+0x78,8))[0];blocks=[struct.unpack('<4IQI4x',uc.mem_read(sp+0x80+i*32,32)) for i in range(count)];results['parser']=dict(status=uc.reg_read(UC_ARM64_REG_X0),count=count,blocks=blocks);print('native ARM parser',results['parser'])
if version=='75':
 emu.hook_add(UC_HOOK_CODE,shaReturn,begin=start+0x3e0,end=start+0x3e0)
 emu.hook_add(UC_HOOK_CODE,parserReturn,begin=start+0x44c,end=start+0x44c)
if version in ('76','77'):
 emu.reg_write(UC_ARM64_REG_SP,stack+0xff000);emu.reg_write(UC_ARM64_REG_LR,0x100000)
 emu.emu_start(sym('_gts_gmu_startup_prepare74'),0,timeout=45000000,count=300000000)
 assert any('preflight-status=' in x['format'] and x['args'][0]==0 for x in logs),'canonical startup failed'
emu.reg_write(UC_ARM64_REG_SP,stack+0xff000);emu.reg_write(UC_ARM64_REG_X0,0);emu.reg_write(UC_ARM64_REG_X1,0x104004);emu.reg_write(UC_ARM64_REG_LR,0x100000)
began=time.monotonic();emu.emu_start(start,0,timeout=45000000,count=300000000)
results.update(kernel_sha256=hashlib.sha256(raw).hexdigest(),logs=logs,seconds=time.monotonic()-began,pc=hex(emu.reg_read(UC_ARM64_REG_PC)),stage=list(struct.unpack('<3I4x2Q32s',emu.mem_read(sym('__ZL11gtsStaged'+version),64)))[:-1],hardware=False,fsr=fsrValue,native_fsr_guard='--real-guard' in sys.argv,limits='actual linked ARM64 SHA/firmware plan/encoding/staging and optional full FSR guard code; resource/CPU views replayed, map/MMIO registers modelled, upstream power/reset callback mocked; no real GPU/GMU execution');print(results['stage'])
if '--hfi78' in sys.argv:
 results['hfi']=list(struct.unpack('<6I',emu.mem_read(sym('__ZL14gtsHfiResult78'),24)))
 rejected=bool(fsrValue&0xc00001fe)
 assert results['hfi']==([0]*6 if rejected else [4,1,1,0,0,0]),results['hfi']
 if not rejected and not cold83:
  words=struct.unpack('<4096I',emu.mem_read(views[4][0],16384));expected=[0,168,6,12,3,3]+[0]*4090
  for q in range(3):expected[6+q*12:18+q*12]=[1,0x60008000+(q+1)*4096,0xa00|q,1024,0,0,1,1,1,0,0,0]
  assert list(words)==expected
  assert any(x['format'].startswith('GTSHFI78 status=') and x['args'][:6]==(0,4,1,1,0,0x60008000) for x in logs)
if rpmh79:
 results['rpmh_inspected']=any(x['format'].startswith('GTSRPMH79 inspected=1') for x in logs)
 assert results['rpmh_inspected']==(not bool(fsrValue&0xc00001fe))
if stage80:
 results['tcs_stage']=list(struct.unpack('<6I',emu.mem_read(sym('__ZL20gtsRpmhStageResult80'),24)))
 assert results['tcs_stage']==([0]*6 if fsrValue&0xc00001fe else [4,12,1,1,1,0]),results['tcs_stage']
 if '--no-rpmh-ack' not in sys.argv and not ('--masked-rpmh-irq' in sys.argv and not vote82):
  for at in [0x1274,0x1278,0x127c,0x128c,0x1290,0x1294,0x1264,0x126c]:assert struct.unpack('<I',emu.mem_read(0x108000+at,4))[0]==0
if vote81:
 results['vote']=list(struct.unpack('<12IQ',emu.mem_read(sym('__ZL15gtsRpmhResult81'),56)))
 if not fsrValue&0xc00001fe:
  assert results['vote'][:6]==([3,10,1,0,0,1] if '--no-rpmh-ack' in sys.argv or ('--masked-rpmh-irq' in sys.argv and not vote82) else [5,20,1,1,1,0]),results['vote']
 else:assert results['vote']==[0]*13
if cold83:
 results['cold_reset_writes']=coldResetWrites;results['cold_commands']=coldCommands
 results['cold_status']=next((list(x['args'][:10]) for x in logs if x['format'].startswith('GTSCOLD83 status=')),None)
 results['cold_protocol']=next((list(x['args'][:8]) for x in logs if x['format'].startswith('GTSCOLD83 protocol=')),None)
 if fsrValue&0xc00001fe or '--no-bw-ack' in sys.argv:
  assert not coldResetWrites and not coldCommands and results['cold_status'] is None
 elif '--no-fw-ready' in sys.argv:
  assert coldResetWrites==[1,0,1] and not coldCommands and results['cold_status'][0]==6,results['cold_status']
 else:
  expectedReset=[1,0,1] if gx84 and ('--no-gx-power' in sys.argv or '--no-perf-ack' in sys.argv) else [1,0]
  assert coldResetWrites==expectedReset and len(coldCommands)==(5 if gx84 else 4) and results['cold_status'][:7]==[0,7,1,0x100,1,1,1],results['cold_status']
  assert results['cold_protocol'][:4]==[0,8,4,0xc6],results['cold_protocol']
if gx84:
 results['gx']=list(struct.unpack('<16IQ',emu.mem_read(sym('__ZL13gtsGxResult84'),72)));results['gx_gpu_reads']=gxGpuReads;results['gx_oob_writes']=gxOobWrites
 if fsrValue&0xc00001fe or '--no-fw-ready' in sys.argv or '--no-bw-ack' in sys.argv:assert results['gx']==[0]*17 and not gxGpuReads and not gxOobWrites
 elif '--no-perf-ack' in sys.argv:assert results['gx'][:7]==[2,1,0,0,0,1,1] and not gxGpuReads and not gxOobWrites
 elif '--no-gx-power' in sys.argv:assert results['gx'][:7]==[4,1,1,1,0,1,1] and not gxGpuReads
 else:assert results['gx'][:7]==[6,1,1,1,1,0,0] and len(gxGpuReads)==2 and gxOobWrites==[0x40000000],results['gx']
results['gpu87_entry_calls']=len(gpu85EntryCalls)
results['limits']+='; GPU86 entry is intercepted at its boundary, context/cache/SQE are verified separately by host tests, not executed by this peer'
assert len(gpu85EntryCalls)==(1 if not fsrValue&0xc00001fe and all(x not in sys.argv for x in ['--no-bw-ack','--no-fw-ready','--no-perf-ack','--no-gx-power']) else 0)
(R/('emulation-v'+('112' if gx84 else '83' if cold83 else '82' if vote82 else '81' if vote81 else '80' if stage80 else '79' if rpmh79 else '78' if '--hfi78' in sys.argv else version)+('-packed' if '--packed' in sys.argv else '')+('-guard-fsr'+format(fsrValue,'x') if '--real-guard' in sys.argv else '')+('-noack' if '--no-rpmh-ack' in sys.argv else '')+('-maskedirq' if '--masked-rpmh-irq' in sys.argv else '')+('-no-bw' if '--no-bw-ack' in sys.argv else '')+('-no-fw' if '--no-fw-ready' in sys.argv else '')+('-no-gx' if '--no-gx-power' in sys.argv else '')+('-no-perf' if '--no-perf-ack' in sys.argv else '')+'.json')).write_text(json.dumps(results,indent=2)+'\n')
refused='--real-guard' in sys.argv and bool(fsrValue if version=='76' else fsrValue&0xc00001fe)
assert results['stage']==([12,0,0,0,0] if refused else [3,1,1,66064,16838656]),results['stage']
