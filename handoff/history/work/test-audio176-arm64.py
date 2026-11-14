from pathlib import Path
import struct,json,hashlib,random
C=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-12/f-tab-s9-ultra-wifi');B=C.parent.parent/'2026-11-11/f-tab-s9-ultra-wifi'
s=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-13/f-tab-s9-ultra-wifi-172-2/work/arm64_base176.py').read_text().split('state={};writes=[];reads=[]',1)[0].replace('gpu-process-render-v112','audio-asp-v172').replace('B=Path(__file__).resolve().parent.parent',f'B=Path({str(B)!r})');exec(compile(s,'packed audio170','exec'))
oldCall=call
def call(n,a):
 try:return oldCall(n,a)
 except Exception:
  pc=emu.reg_read(UC_ARM64_REG_PC);near=sorted((v,k) for k,v in symbols.items() if v<=pc)[-1];print('PC',hex(pc),'LR',hex(emu.reg_read(UC_ARM64_REG_LR)),'near',near,'bytes',bytes(emu.mem_read(pc,16)).hex(),'state',len(state.get('ops',[])) if 'state' in globals() else 0);raise

def hook(name,fn):emu.hook_add(UC_HOOK_CODE,fn,begin=sym(name),end=sym(name))
def args(n):return [emu.reg_read(UC_ARM64_REG_X0+i) for i in range(n)]
# Run the target ARM64 compiler-runtime quotient against Python's independent
# arbitrary-precision arithmetic, including denominators above2^127.
rng=random.Random(170);wide=[]
for i in range(200):
 a=rng.getrandbits(128);b=rng.getrandbits(128) or 1
 if i<100:b=rng.getrandbits(64) or 1
 lo=call('___udivti3',[a&((1<<64)-1),a>>64,b&((1<<64)-1),b>>64]);q=lo|(emu.reg_read(UC_ARM64_REG_X1)<<64);assert q==a//b,(a,b,q,a//b)
wide.append('200 independent 128-bit quotient cases')

# Actual final ARM64 register programs and transaction runner. Physical bus is
# the sole transfer peer. ID/OTP and PLL control branches are checked separately
# from their exact production source under ASan/UBSan (audio-control171.json).
run=next(n for n in symbols if '10runProgramEjPK' in n)
transfer=next(n for n in symbols if '8transferEjh' in n)
identify=next(n for n in symbols if '9setupAmpsEvE8identify' in n)
state={}
def io(*unused):
 first=args(4)
 if 0x30<=first[0]<=0x33:bus,address,act,value=0,*first[:3]
 else:bus,address,act,value=first
 assert bus==0 and 0x30<=address<=0x33,(bus,address,hex(act),hex(value))
 data=bytes(emu.mem_read(act,20));length,readLength,delay=struct.unpack_from('<III',data,8);assert not delay and (length,readLength) in [(4,4),(8,0)]
 reg=int.from_bytes(data[:4],'big');state['ops'].append((address,reg,bool(readLength)))
 if state['fail']==address:ret(0);return
 registers=state['regs'][address]
 if readLength:emu.mem_write(value,struct.pack('<I',registers.get(reg,0)))
 else:registers[reg]=int.from_bytes(data[4:8],'big');state['writes'].append((address,reg,registers[reg]))
 ret(1)
hook(transfer,io);hook('_IOSleep',lambda *a:ret())
state=dict(regs={a:{0:0x35a450,4:0xb2,0xe01c:2,0xe018:2,0x2018:0x3323,0x201c:0x10} for a in range(0x30,0x34)},fail=0,writes=[],ops=[])
steps=0x120000;runState=0x123000
for amp in range(4):
 assert call(run,[amp,sym(identify),3,runState])==1
 assert struct.unpack('<3I',emu.mem_read(runState+24,12))==(0x35a450,0xb2,2)
 n=call('_cs35_init_program',[steps,0 if amp<2 else 1]);assert 19<n<=80
 assert call(run,[amp,steps,n,runState])==1
 r=state['regs'][0x30+amp];assert r[0x2014]==0 and not r[0x2018]&1
 assert r[0x4c00]==(8 if amp<2 else 9) and r[0x7000]&0x7ff==0x7a0 and r.get(0x7800,0)&0x300==0
 n=call('_cs35_power_up_program',[steps]);assert call(run,[amp,steps,n,runState])==1
 assert struct.unpack('<I',emu.mem_read(runState+24,4))[0]==2 and not r[0x2018]&1,'amplifier must remain disabled until caller verifies PLL'
 assert r[0x201c]==(0x10|(1<<27));n=call('_cs35_power_down_program',[steps]);assert call(run,[amp,steps,n,runState])==1;assert r[0x2014]==0 and not r[0x2018]&1 and r[0x201c]==0x10
# A failed physical transfer is returned immediately to the stream owner.
state['fail']=0x31;before=len(state['writes']);n=call('_cs35_init_program',[steps,0]);assert call(run,[1,steps,n,runState])==0 and len(state['writes'])==before
report=dict(passed=True,hardware=False,kernel_sha256=hashlib.sha256(raw).hexdigest(),wide=wide,amplifier_cases=['four actual ARM64 identification reads','four actual init programs and big-endian transfers','LLRR PCM routing','10 dBV analog and -12 dB digital gain','power-up retains mute until caller checks PLL','power-down','I2C failure propagates'],actual_final_ARM64=True,limits='Physical I2C and delay controlled; ID/OTP/PLL decisions separately tested from production source; speaker sound and DSP PCM progress require tablet')
(R/'tests/audio173-arm64.json').write_text(json.dumps(report,indent=2)+'\n');print('PASS170 packed ARM64 wide arithmetic and CS35L45 programs/runner')

