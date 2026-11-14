from pathlib import Path
import re,hashlib,json,struct
C=Path(__file__).resolve().parents[1]
exec(compile((C/'work/arm64_base176.py').read_text().split('state={};writes=[];reads=[]',1)[0].replace('count=1000000','count=30000000'),'ARM64 GPU hash audit','exec'))
P=Path.home()/'unixnu-work/UniXNU-gts9uwifi/package'
h=(P/'GtsGmuFirmware74.h').read_text()
def array(name):return bytes(int(x,16) for x in re.findall(r'0x([0-9a-fA-F]+)',h.split(name+'[]={',1)[1].split('};',1)[0]))
expected=array('gtsGmuExpectedSha74');firmware=array('gtsGmuFirmware74')
address=sym('__ZL16gtsGmuFirmware74');embedded=bytes(emu.mem_read(address,len(firmware)));digestAddress=sym('__ZL19gtsGmuExpectedSha74')
rows=[];func='__ZN18NativeAdrenoSha2564hashEPKhmPh';out=0x120000
for name,at,data in [('abc',0x110000,b'abc'),('firmware',address,embedded)]:
    if name=='abc':emu.mem_write(at,data)
    emu.mem_write(out,bytes(32));call(func,[at,len(data),out]);actual=bytes(emu.mem_read(out,32))
    rows.append(dict(name=name,expected=hashlib.sha256(data).hexdigest(),ARM64=actual.hex(),match=actual==hashlib.sha256(data).digest()))
record=dict(hardware=False,firmware_bytes=len(firmware),embedded_matches_source=embedded==firmware,source_sha256=hashlib.sha256(firmware).hexdigest(),expected_constant=bytes(emu.mem_read(digestAddress,32)).hex(),vectors=rows,kernel_sha256=hashlib.sha256(raw).hexdigest())
(C/'outputs/v176-GPU哈希审查.json').write_text(json.dumps(record,indent=2));print(json.dumps(record,indent=2))
