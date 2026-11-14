#!/usr/bin/env python3
"""Build the SM-X910/21H461 owner-signed launch cache with one GPU probe job.

Preserves every original cache value; does not modify a sealed system image or
disable launchd/Security/AMFI validation. Add the reported CDHash using the
existing owner trust-bundle interface before staging this cache.
"""
from pathlib import Path
import argparse,hashlib,json,plistlib,struct
ORIGINAL='f1b99c4e3e738cb1c2622ad82f5e78cd2fbd1f88c8ced13c423aabf91b2b22eb'
def build(original,job):
 assert hashlib.sha256(original).hexdigest()==ORIGINAL,'Expected original21H461 launchd.plist'
 base=plistlib.loads(original);assert len(base['LaunchDaemons'])==561
 assert job['Label']=='org.blu-sharky.adrenoprobed' and job['ProgramArguments']==['/private/var/ngpu/bin/gtsgpuprobe113'] and job['RunAtLoad'] is True and job['KeepAlive'] is False
 key='/System/Library/LaunchDaemons/org.blu-sharky.adrenoprobed.plist';assert key not in base['LaunchDaemons']
 base['LaunchDaemons'][key]=job;data=plistlib.dumps(base,fmt=plistlib.FMT_BINARY,sort_keys=False)
 check=plistlib.loads(data);assert check['LaunchDaemons'].pop(key)==job and check==plistlib.loads(original)
 # Apple cs_blobs.h: normal SHA256 CodeDirectory + empty requirements set.
 # This is an explicit owner ad-hoc signature, not a claimed Apple signature.
 req=struct.pack('>III',0xfade0c01,12,0);identifier=b'org.unixnu.gtsgpulaunch114\0';pages=(len(data)+4095)//4096
 start=88+len(identifier)+64;length=start+32*pages
 cd=struct.pack('>9I4B4I4Q',0xfade0c02,length,0x20400,2,start,88,2,pages,len(data),32,2,0,12,0,0,0,0,0,0,0,0)
 cd+=identifier+hashlib.sha256(req).digest()+bytes(32)+b''.join(hashlib.sha256(data[i:i+4096]).digest() for i in range(0,len(data),4096))
 assert len(cd)==length
 signature=struct.pack('>7I',0xfade0cc0,28+len(cd)+12,2,0,28,2,28+len(cd))+cd+req
 return data,signature,dict(original_jobs=561,added_jobs=1,owner_signed=True,code_directory_flags='CS_ADHOC',code_directory_pages=pages,cdhash=hashlib.sha256(cd).digest()[:20].hex(),sha256=hashlib.sha256(data).hexdigest(),signature_sha256=hashlib.sha256(signature).hexdigest())
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--original-cache',type=Path,required=True);p.add_argument('--job',type=Path,required=True);p.add_argument('--out-dir',type=Path,required=True);a=p.parse_args()
 data,signature,report=build(a.original_cache.read_bytes(),plistlib.loads(a.job.read_bytes()));a.out_dir.mkdir(parents=True,exist_ok=False)
 (a.out_dir/'launchd.plist').write_bytes(data);(a.out_dir/'launchd.plist.sig').write_bytes(signature);(a.out_dir/'build.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
