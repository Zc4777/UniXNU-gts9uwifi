#!/usr/bin/env python3
"""SM-X910/21H461: sign an owner cache using the observed DumpPanic startup entry.

Only its ProgramArguments changes. The owner launcher spawns a once-per-boot
GPU probe, then execs /usr/libexec/DumpPanic with the original argv/environment.
"""
from pathlib import Path
import argparse,hashlib,json,plistlib,struct
ORIGINAL='f1b99c4e3e738cb1c2622ad82f5e78cd2fbd1f88c8ced13c423aabf91b2b22eb'
def build(original):
 assert hashlib.sha256(original).hexdigest()==ORIGINAL
 base=plistlib.loads(original);key='/System/Library/LaunchDaemons/com.apple.DumpPanic.plist';job=base['LaunchDaemons'][key]
 assert len(base['LaunchDaemons'])==561 and job['RunAtLoad'] is True and job['ProgramArguments']==['/usr/libexec/DumpPanic'] and 'Program' not in job and 'UserName' not in job
 job['ProgramArguments']=['/private/var/ngpu/bin/gtsgpulaunch115']
 data=plistlib.dumps(base,fmt=plistlib.FMT_BINARY,sort_keys=False)
 check=plistlib.loads(data);check['LaunchDaemons'][key]['ProgramArguments']=['/usr/libexec/DumpPanic'];assert check==plistlib.loads(original)
 req=struct.pack('>III',0xfade0c01,12,0);identifier=b'org.unixnu.gtsgpulaunch115cache\0';pages=(len(data)+4095)//4096;start=88+len(identifier)+64;length=start+32*pages
 cd=struct.pack('>9I4B4I4Q',0xfade0c02,length,0x20400,2,start,88,2,pages,len(data),32,2,0,12,0,0,0,0,0,0,0,0)
 cd+=identifier+hashlib.sha256(req).digest()+bytes(32)+b''.join(hashlib.sha256(data[i:i+4096]).digest() for i in range(0,len(data),4096));assert len(cd)==length
 signature=struct.pack('>7I',0xfade0cc0,28+len(cd)+12,2,0,28,2,28+len(cd))+cd+req
 return data,signature,dict(jobs=561,changed_fields=[key+':ProgramArguments'],carrier_original='/usr/libexec/DumpPanic',owner_signed=True,signature_flags='CS_ADHOC',pages=pages,cdhash=hashlib.sha256(cd).digest()[:20].hex(),sha256=hashlib.sha256(data).hexdigest(),signature_sha256=hashlib.sha256(signature).hexdigest())
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--original-cache',type=Path,required=True);p.add_argument('--out-dir',type=Path,required=True);a=p.parse_args();data,sig,report=build(a.original_cache.read_bytes());a.out_dir.mkdir(parents=True,exist_ok=False)
 (a.out_dir/'launchd.plist').write_bytes(data);(a.out_dir/'launchd.plist.sig').write_bytes(sig);(a.out_dir/'build.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
