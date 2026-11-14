#!/usr/bin/env python3
"""Qualify a normal owned event-driver subclass against this exact original iOS17 family."""
from pathlib import Path
import hashlib,json,struct,subprocess,sys,shutil
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'build/gts-edge59';OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT/'kits/XnuPrelink'));from native_prelink import macho,backed_offset,exports
sys.path.insert(0,str(ROOT/'scripts'));from kernel_target import TRIPLE

def run(cmd,**kw):return subprocess.check_output([str(x) for x in cmd],timeout=90,**kw)
def require(v,msg):
 if not v:raise SystemExit(msg)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
p=Path('/mnt/f/Tab S9 Ultra WIFI/out/hid-parser-v58-20261111/kernel/kernel.original.macho');raw=p.read_bytes();plan=json.loads((p.parent/'kernel.json').read_text());m=macho(raw)
require(sha(p)==plan['candidate_sha256'],'Exact reference plan')
family='com.apple.iokit.IOHIDFamily';e=next(x for x in plan['extents'] if x['module']==family and x['segment']=='__TEXT_EXEC')
def read(a,n):return raw[backed_offset(m['segments'],a,n,len(raw)):][:n]
require(hashlib.sha256(read(e['va'],e['size'])).hexdigest()==plan['original_executable_sha256'][family]=='7e4c5104814f2e773d5be13d092dec53ee44ba5a61a81264b229780406e86b72','Full original HID instructions')
names={n:a for a,ns in exports(raw,m).items() for n in ns}
def address(pc,reg):
 a,b=struct.unpack('<2I',read(pc,8));require(a&0x9f00001f==0x90000000|reg and b&0xffc003ff==0x91000000|(reg<<5)|reg,'Actual ADRP/ADD getter or constructor')
 imm=((a>>5)&0x7ffff)*4+((a>>29)&3);imm-=1<<21 if imm&(1<<20) else 0;return (pc&~4095)+(imm<<12)+((b>>10)&4095)
def branch(pc):
 w=struct.unpack('<I',read(pc,4))[0];require(w&0x7c000000==0x14000000,'Actual direct branch');v=w&0x3ffffff;return pc+4*(v-(1<<26) if v&(1<<25) else v)
vptr=address(0xfffffff004af09bc,8);require(vptr==0xfffffff005d06a68,'Original driver vptr')
methods=struct.unpack('<220Q',read(vptr,1760));base=struct.unpack('<168Q',read(names['__ZTV9IOService']+16,1344))
changed=[i for i in range(168) if methods[i]!=base[i]];require(changed==[0,1,7,12,14,21,44,77,86,87,89,91,92,93,101,132,140],'Exact original prefix override map')
require(all(methods) and read(vptr+1760,24)==bytes(24) and names['___cxa_pure_virtual'] not in methods,'Exact concrete 220-slot class')
require(struct.unpack('<I',read(0xfffffff004af0990,4))[0]==0x52802103,'Original metaclass instance size264')
require(branch(0xfffffff004af09b8)==0xfffffff004aeaff4 and branch(0xfffffff004af09f0)==branch(0xfffffff004af09f4),'Actual protected constructor/destructor ancestry')
meta=address(methods[7],0);require(read(methods[7]+8,4)==bytes.fromhex('c0035fd6'),'Complete original class metadata getter')
require(methods[198]==0xfffffff004aface8 and read(methods[198],32)==bytes.fromhex('f85fbca9f65701a9f44f02a9fd7b03a9fdc30091f30302aaf40301aaf50300aa'),'Original dispatch event/options preserved at slot198')
eventV=address(0xfffffff004afb130,8);ev=struct.unpack('<37Q',read(eventV,296));require(eventV==0xfffffff005d07318 and read(eventV+296,24)==bytes(24),'Original concrete event vtable37')
require(ev[18]==0xfffffff004afcf90 and read(ev[18],12)==bytes.fromhex('080840f9000540b9c0035fd6'),'Complete getType body')
require([ev[i] for i in [23,24,25]]==[0xfffffff004afcfb8,0xfffffff004afefdc,0xfffffff004afe4c4],'Actual integer/set/fixed field API slots')
require(read(0xfffffff004b01e7c,8)==bytes.fromhex('000c40f9c0035fd6') and read(e['va'],e['size']).count(bytes.fromhex('000c40f9c0035fd6'))==1,'Unique complete public getChildren getter, not private access')
header='''// Generated opaque original storage and qualified public dispatch ABI. Never instantiate the event view.
#pragma once
#include <IOKit/IOService.h>
#include <libkern/c++/OSArray.h>
class IOHIDEvent:public OSObject {
protected:
 IOHIDEvent(); // opaque view: declared only; no runtime construction
public:
 virtual void appendChild(IOHIDEvent *);
 virtual uint64_t getTimeStamp();
 virtual void setTimeStamp(uint64_t);
 virtual uint32_t getType();
 virtual void setType(uint32_t);
 virtual uint32_t getPhase();
 virtual void setPhase(uint32_t);
 virtual IOHIDEvent *getEvent(uint32_t,IOOptionBits=0);
 virtual int32_t getIntegerValue(uint32_t,IOOptionBits=0);
 virtual void setIntegerValue(uint32_t,int32_t,IOOptionBits=0);
 virtual int32_t getFixedValue(uint32_t,IOOptionBits=0);
 OSArray *getChildren();
};
class IOHIDEventDriver:public IOService {
 OSDeclareDefaultStructors(IOHIDEventDriver)
 unsigned char originalPrivate[264-sizeof(IOService)];
public:
 IOReturn Dispatch(IORPC) override;
 void free() override;
 bool init(OSDictionary * =nullptr) override;
 IOReturn setProperties(OSObject *) override;
 bool didTerminate(IOService *,IOOptionBits,bool *) override;
 bool start(IOService *) override;
 void stop(IOService *) override;
 void close(IOService *,IOOptionBits=0) override;
 bool handleOpen(IOService *,IOOptionBits,void *) override;
 void handleClose(IOService *,IOOptionBits) override;
 bool handleIsOpen(const IOService *) const override;
 bool matchPropertyTable(OSDictionary *,SInt32 *) override;
 IOReturn message(UInt32,IOService *,void *) override;
 IOReturn newUserClient(task_t,void *,UInt32,OSDictionary *,IOUserClient **) override;
'''
for i in range(168,220):header+=(' virtual void dispatchEvent(IOHIDEvent *,IOOptionBits=0);\n' if i==198 else f' virtual __attribute__((deprecated("Unqualified inherited target, never call from source"))) void opaque{i}();\n')
header+='};\nstatic_assert(sizeof(IOHIDEventDriver)==264,"Original driver private extent");\n';(OUT/'OriginalHidEventDriverABI.h').write_text(header)
r=json.loads((ROOT/'build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/iokit/DEVELOPMENT/IOPlatformExpert.cpo.json').read_text().strip().rstrip(','))
def compile(source,target):
 cmd=[];args=r['arguments'];i=0
 while i<len(args):
  v=args[i]
  if v==r['file']:cmd.append(str(source))
  elif v=='-o':cmd+=['-o',str(target)];i+=1
  elif v=='-Xclang' and args[i+1].startswith('-W'):i+=1
  elif not v.startswith('-W'):cmd.append(v)
  i+=1
 cmd+=['-Wall','-Wextra','-Werror','-Wno-unused-parameter','-Wno-unnecessary-virtual-specifier','-Wno-c99-designator','-Wno-reorder-init-list','-Wno-deprecated-enum-enum-conversion','-Wno-missing-designated-field-initializers','-mgeneral-regs-only','-I',str(ROOT/'.cache/xnu-work/osfmk'),'-I',str(OUT)]
 run(cmd,cwd=r['directory'])
def objectVtable(path,symbol,count):
 data=path.read_bytes();im=macho(data);co=next(o for c,o,n in im['commands'] if c==2);so,n,st,ss=struct.unpack_from('<4I',data,co+8);symbols=[]
 for i in range(n):
  ix,k,s,d,a=struct.unpack_from('<IBBHQ',data,so+16*i);symbols.append((data[st+ix:data.index(bytes([0]),st+ix)].decode(),a,k))
 vt=next(a for n,a,k in symbols if n==symbol);rel={}
 for g in im['segments']:
  for s in g['sections']:
   if s['va']<=vt<s['va']+s['size']:
    ro,rc=struct.unpack_from('<2I',data,s['command_offset']+56)
    for i in range(rc):
     off,b=struct.unpack_from('<2I',data,ro+8*i)
     if b>>27&1 and b>>28==0 and b>>25&3==3:rel[s['va']+off]=symbols[b&0xffffff][0]
 row=[rel.get(vt+16+8*i) for i in range(count)];require(all(row) and vt+16+8*count not in rel,'Compiled vtable extent '+symbol);return row,symbols,im,data
probe=OUT/'EventProbe.cpp';probe.write_text('#include "OriginalHidEventDriverABI.h"\nclass EventProbe:public IOHIDEvent {public:uint32_t getType()override{return 11;}};\nIOHIDEvent *eventProbe(){return new EventProbe;}\n');compile(probe,OUT/'EventProbe.o')
row,_,_,_=objectVtable(OUT/'EventProbe.o','__ZTV10EventProbe',26);require('getType' in row[18] and 'getIntegerValue' in row[23] and 'setIntegerValue' in row[24] and 'getFixedValue' in row[25],'Compiled public event API virtual slots18/23/24/25')
source=ROOT/'kits/gts9uwifi/GtsHidEdge59.cpp';obj=OUT/'GtsHidEdge59.o';compile(source,obj);row,symbols,om,data=objectVtable(obj,'__ZTV12GtsHidEdge59',220)
bindings={'__ZN16IOHIDEventDriverC2EPK11OSMetaClass':0xfffffff004af09b0,'__ZN16IOHIDEventDriverD2Ev':0xfffffff004af09f0,'__ZN16IOHIDEventDriver10gMetaClassE':meta,'__ZTV16IOHIDEventDriver':vptr-16,'__ZN10IOHIDEvent11getChildrenEv':0xfffffff004b01e7c};owned=[]
for i,n in enumerate(row):
 if n.startswith(('__ZN12GtsHidEdge59','__ZNK12GtsHidEdge59')):owned.append(i)
 elif '16IOHIDEventDriver' in n:bindings[n]=methods[i]
 else:require(i<168 and names.get(n)==methods[i],'Inherited native entry '+str(i)+' '+n)
require(owned==[0,1,7,198],'Only normal derived destructor/meta/dispatch overrides')
undefined={n for n,a,k in symbols if k==1 and ('16IOHIDEventDriver' in n or '10IOHIDEvent' in n)};require(undefined==set(bindings),'Exact original imports, including public child getter')
asm=OUT/'original-bindings.S';asm.write_text(''.join(f'.globl {n}\n.set {n}, {a:#x}\n' for n,a in sorted(bindings.items())));run(['xcrun','clang','-target',TRIPLE,'-c',asm,'-o',OUT/'original-bindings.o'])
late=OUT/'GtsHidEdge59.late.o';run([shutil.which('llvm-objcopy'),'--remove-section=__DATA,__mod_init_func',obj,late])
def code(blob,image):s=next(s for g in image['segments'] for s in g['sections'] if s['name']=='__text');return blob[s['fileoff']:s['fileoff']+s['size']]
require(code(data,om)==code(late.read_bytes(),macho(late.read_bytes())),'Own instructions unchanged by deferred metadata registration')
(OUT/'abi-audit.json').write_text(json.dumps(dict(original_text_sha256=plan['original_executable_sha256'][family],driver_slots=220,driver_size=264,owned_slots=owned,event_slots=37,event_known_call_slots=[18,23,24,25],child_public_getter=hex(0xfffffff004b01e7c),bindings={n:hex(a) for n,a in bindings.items()},source_sha256={str(x.relative_to(ROOT)):sha(x) for x in [source,ROOT/'kits/gts9uwifi/GtsEdgePolicy59.h']},hardware_tested=False,foreign_vtables_modified=False),indent=2)+'\n')
print('PASS normal edge subclass: exact original220-slot/264-byte driver, four inherited event APIs, complete public child getter, only own dispatch override; no Apple edits')
