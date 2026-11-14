from pathlib import Path
import struct,json,zlib,hashlib
B=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-11/f-tab-s9-ultra-wifi');C=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-12/f-tab-s9-ultra-wifi');R=B/'work/audio-asp-v172';P=B/'work/gpu-loader-trace-v151';s=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-13/f-tab-s9-ultra-wifi-172-2/work/arm64_base177.py').read_text();s=s[:s.index('state={};writes=[];reads=[]')].replace('gpu-process-render-v112','audio-asp-v172').replace('B=Path(__file__).resolve().parent.parent',"B=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-11/f-tab-s9-ultra-wifi')");exec(compile(s,'actual152 installer','exec'))
assert '_native_gpu_addon_install' in symbols
rawAddon=(R/'firmware-final/payload-verified/EFI/UniXNU/Payloads/kernel.macho.gpuaddon').read_bytes();priorAddon=(P/'firmware-final/payload-verified/EFI/UniXNU/Payloads/kernel.macho.gpuaddon').read_bytes()
def parse(data):
 at=24;out={}
 for i in range(struct.unpack_from('<I',data,8)[0]):
  n,mode,size,packed=struct.unpack_from('<IIQQ',data,at);at+=24;name=data[at:at+n-1].decode();at+=(n+7)&~7;body=zlib.decompress(data[at:at+packed]);at+=(packed+7)&~7;assert len(body)==size;out['/private/var/ngpu/'+name]=(mode,body)
 return out
emu.mem_map(0x200000,0x9000000);addonBase=0x200000;bufferBase=0x1000000;state={}
def cstr(at,maxlen=512):return bytes(emu.mem_read(at,maxlen)).split(b'\0',1)[0].decode()
def hook(name,fn):
 if name in symbols:emu.hook_add(UC_HOOK_CODE,fn,begin=sym(name),end=sym(name))
def args(n):return [emu.reg_read(UC_ARM64_REG_X0+i) for i in range(n)]
def available(*unused):
 a,b=args(2);emu.mem_write(a,struct.pack('<Q',addonBase));emu.mem_write(b,struct.pack('<Q',len(state['addon'])));ret(1)
def allocate(*unused):
 ret(0x5000000)
def copy(*unused):
 dest,source,size=args(3);emu.mem_write(dest,bytes(emu.mem_read(source,size)));ret(dest)
def zero(*unused):
 dest,size=args(2);emu.mem_write(dest,bytes(size));ret()
def memset(*unused):
 dest,value,size=args(3);emu.mem_write(dest,bytes([value&255])*size);ret(dest)
def snprintf(*unused):
 dest,size,fmt=args(3);name=struct.unpack('<Q',emu.mem_read(emu.reg_read(UC_ARM64_REG_SP),8))[0];assert cstr(fmt)=='/private/var/ngpu/%s';line=('/private/var/ngpu/'+cstr(name)).encode();assert len(line)+1<=size;emu.mem_write(dest,line+b'\0');ret(len(line))
def initialize(*unused):
 ptr,window,version,size=args(4);assert size==112,(size,window);ret(0)
def inflate(*unused):
 ptr,flush=args(2);inAt=struct.unpack('<Q',emu.mem_read(ptr,8))[0];inSize=struct.unpack('<I',emu.mem_read(ptr+8,4))[0];outAt=struct.unpack('<Q',emu.mem_read(ptr+24,8))[0];outSize=struct.unpack('<I',emu.mem_read(ptr+32,4))[0];data=zlib.decompress(bytes(emu.mem_read(inAt,inSize)));assert len(data)==outSize;emu.mem_write(outAt,data);emu.mem_write(ptr+8,struct.pack('<I',0));emu.mem_write(ptr+16,struct.pack('<Q',inSize));emu.mem_write(ptr+32,struct.pack('<I',0));emu.mem_write(ptr+40,struct.pack('<Q',len(data)));ret(1)
def write(*unused):
 path,data,size,mode,ctx=args(5);name=cstr(path);value=(mode,bytes(emu.mem_read(data,size)));state['calls'].append(name);equal=state['files'].get(name)==value;state['files'][name]=value;ret(-1 if equal else 0)
def panic(*unused):
 values=struct.unpack('<4Q',emu.mem_read(emu.reg_read(UC_ARM64_REG_SP),32));details=[]
 for value in values:
  try:details.append(cstr(value))
  except Exception:details.append(hex(value))
 raise AssertionError('panic '+str(details)+' LR='+hex(emu.reg_read(UC_ARM64_REG_LR)))
hook('_native_ram_block_gpu_addon',available);hook('_vfs_context_current',lambda *a:ret(0x123000));hook('_native_gpu_addon_write',write);hook('_native_gpu_addon_parents',lambda *a:ret(0));hook('_snprintf',snprintf);hook('_memcpy',copy);hook('_memmove',copy);hook('_bzero',zero);hook('_memset',memset);hook('_inflateInit2_',initialize);hook('_inflate',inflate);hook('_inflateEnd',lambda *a:ret(0));hook('_panic',panic)
for name in ['_kalloc_data_external','_kalloc_type_var_impl','_kalloc_type_impl','_kalloc_type_var_impl_external','_kalloc_data','_kalloc_type_var_impl_internal','_kalloc_type_impl_internal','_kalloc_ext','_kalloc_large']:hook(name,allocate)
for name in ['_kfree_data_external','_kfree_data','_kfree_type_var_impl','_kfree_type_impl','_kfree_type_var_impl_internal','_kfree_type_impl_internal','_kfree_ext','_kfree_large']:hook(name,lambda *a:ret())

bootstrap=(B/'work/panel120-clean-v169/userdata/gpu-bootstrap169.bin').read_bytes();manifest=(B/'work/panel120-clean-v169/userdata/root-header.bin').read_bytes();meta=json.loads((B/'work/panel120-clean-v169/userdata/bootstrap.json').read_text())
expected=parse(rawAddon);essential=parse(bootstrap);hashing={}
assert len(expected)==14 and len(essential)==2 and not set(expected)&set(essential)
resident_files=dict(essential)
def find(*unused):
 name,lun,first,blocks=args(4);assert cstr(name)=='userdata'
 for ptr,fmt,val in [(lun,'<I',0),(first,'<Q',3626496),(blocks,'<Q',62275575-3626496)]:emu.mem_write(ptr,struct.pack(fmt,val))
 ret(1)
def read(*unused):
 lun,lba,n,dst=args(4);assert lun==0 and 1<=n<=128
 if state['case']=='read failure':ret(0);return
 offset=(lba-3626496)*4096
 if offset==0:data=state['header']
 else:
  at=offset-meta['offset'];assert 0<=at<(len(bootstrap)+4095)//4096*4096
  data=state['bootstrap'][at:at+n*4096];data+=bytes(n*4096-len(data))
 emu.mem_write(dst,data);ret(1)
def sha_init(*unused):hashing[args(1)[0]]=hashlib.sha256();ret()
def sha_update(*unused):
 ptr,data,size=args(3);hashing[ptr].update(bytes(emu.mem_read(data,size)));ret()
def sha_final(*unused):
 dest,ptr=args(2);emu.mem_write(dest,hashing.pop(ptr).digest());ret()
hook('_native_ufs_part_find',find);hook('_native_ufs_part_read',read)
hook('_SHA256_Init',sha_init);hook('_SHA256_Update',sha_update);hook('_SHA256_Final',sha_final)
def io_allocate(*unused):
 size=args(2)[0];size=args(2)[1] if size>=0x2000000 else size;assert size<0x2000000,hex(size)
 at=state['alloc'];state['alloc']+=(size+4095)//4096*4096;ret(at)
# IOMalloc is an ABI function (the kernel's allocator path underneath it remains mocked).
for name in symbols:
 if 'IOMalloc' in name and ('_IOMalloc' in name or '8IOMalloc' in name):hook(name,io_allocate)
 if 'IOFree' in name and ('_IOFree' in name or '6IOFree' in name):hook(name,lambda *a:ret())
results=[]
for label in ['fresh Data','existing userdata','damaged bootstrap','damaged manifest','read failure']:
 header=bytearray(manifest);extra=bootstrap
 if label=='existing userdata':struct.pack_into('<I',header,12,4)
 if label=='damaged manifest':header[100]^=1
 if label=='damaged bootstrap':extra=extra[:100]+bytes([extra[100]^1])+extra[101:]
 files={} if label!='existing userdata' else dict(resident_files)
 state=dict(case=label,addon=rawAddon,header=bytes(header),bootstrap=extra,alloc=bufferBase,files=files,calls=[])
 emu.mem_write(addonBase,rawAddon)
 for name in ['written','same','failed','error']:emu.mem_write(sym('_native_gpu_addon_'+name),bytes(4))
 emu.mem_write(sym('_native_gpu_addon_files'),struct.pack('<i',-1));call('_native_gpu_addon_install',[1,0x130000])
 counters={name:struct.unpack('<i',emu.mem_read(sym('_native_gpu_addon_'+name),4))[0] for name in ['files','written','same','failed','error']}
 if label in ['fresh Data','existing userdata']:
  allfiles={**expected,**essential};assert state['files']==allfiles,(label,set(state['files']),set(allfiles))
  writes=16 if label=='fresh Data' else 14
  assert counters==dict(files=writes,written=writes,same=0,failed=0,error=0),(label,counters)
  assert len(state['calls'])==writes
 else:
  assert not state['calls'] and not state['files'] and counters['error']!=0,(label,counters)
 results.append(dict(case=label,counters=counters))
(R/'tests/installer173-arm64.json').write_text(json.dumps(dict(passed=True,hardware=False,kernel_sha256=hashlib.sha256(raw).hexdigest(),cases=results,actual_provider_and_installer=True,limits='Actual final kernel ARM64 flow; controlled UFS/VFS, allocator and SHA/zlib peers; physical fresh boot pending'),indent=2)+'\n')
print('PASS169 actual packed ARM64 bootstrap authentication and fresh/existing Data install; corruption and I/O refuse before writes')

