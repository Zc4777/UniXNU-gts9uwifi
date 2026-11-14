#!/usr/bin/env python3
"""Assign exact owner service/tool roles using target original trust categories.
Only two constraintCategory bytes change. No executable or security decision edits.
"""
from pathlib import Path
import argparse,hashlib,struct,json
def build(base,users,cache):
 count=struct.unpack_from('<I',base)[0];assert count==5;starts=list(struct.unpack_from('<5I',base,4))+[len(base)];owner=starts[1];assert starts[2]-owner==96 and struct.unpack_from('<I',base,owner)[0]==2 and struct.unpack_from('<I',base,owner+20)[0]==3
 hashes={users['launcher']['cdhash']:('system-service',1),users['probe']['cdhash']:('ordinary-tool',2),cache['cdhash']:('cache-data',0)};assert len(hashes)==3
 # Exact target references, identified independently from original signed programs.
 original={}
 for at in range(starts[0]+24,starts[1],24):original[base[at:at+20].hex()]=base[at+22]
 assert original['8e68c936c7adfdac80daf2cd9109acda9d1e9f74']==1
 out=bytearray(base);changes=[];seen=set()
 for at in range(owner+24,starts[2],24):
  h=base[at:at+20].hex();role,category=hashes[h];seen.add(h);assert base[at+20:at+24]==bytes([2,0,0,0]);out[at+22]=category
  if category:changes.append(dict(offset=at+22,cdhash=h,role=role,old=0,new=category))
 assert seen==set(hashes) and [i for i,(a,b) in enumerate(zip(base,out)) if a!=b]==[r['offset'] for r in changes] and len(changes)==2
 return bytes(out),dict(passed=True,hardware=False,changes=changes,base_sha256=hashlib.sha256(base).hexdigest(),candidate_sha256=hashlib.sha256(out).hexdigest(),original_modules_0_2_3_4_identical=True,all_cdhashes_signatures_flags_and_UUIDs_unchanged=True,limits='Explicit owner trust roles only. Original AMFI constraints and volume/parent checks remain; hardware acceptance is pending.')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',type=Path,required=True);p.add_argument('--users',type=Path,required=True);p.add_argument('--cache',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args();data,report=build(a.base.read_bytes(),json.loads(a.users.read_text()),json.loads(a.cache.read_text()));assert not a.out.exists();a.out.write_bytes(data);a.report.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
