#!/usr/bin/env python3
"""Build the official Adreno740 GMU-context subset, without service registration."""
from pathlib import Path
import subprocess,json,hashlib,runpy
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'build/gts-gmu72';OUT.mkdir(parents=True,exist_ok=True)
A=ROOT/'refer/Adreno740';K=ROOT/'kits/ArmSmmu4K'
assert (A/'NativeAdrenoGmuContext.cpp').is_file() and (K/'ArmSmmu4K.c').is_file()
def record(name):return json.loads((ROOT/'build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837'/name).read_text().strip().rstrip(','))
c=record('bsd/DEVELOPMENT/kern_exec.o.json');cpp=record('iokit/DEVELOPMENT/IOPlatformExpert.cpo.json')
units=['NativeAdrenoCpu','NativeAdrenoPool','NativeAdrenoMemory','NativeAdrenoSmmuMemory','NativeAdrenoSmmuContext','NativeAdrenoGmuMemory','NativeAdrenoGmuContext','NativeAdrenoVm','NativeAdrenoSha256','NativeAdrenoGpuContext','NativeAdrenoRing','NativeAdrenoPreempt','NativeAdrenoPwrup','NativeAdrenoCpInit','NativeAdrenoSubmit','NativeAdrenoUserClient','NativeAdrenoTimer','NativeAdrenoPublish']
# Bind command DB extent to the tablet's actual stock-derived boot DTB, not reference-board RAM.
dtb=ROOT/'build/gts9uwifi/gts9uwifi.dtb';node='/reserved-memory/aop_cmd_db_region@81c60000'
reg=[int(v,16) for v in subprocess.check_output(['fdtget','-t','x',dtb,node,'reg'],text=True).split()]
assert reg==[0,0x81c60000,0,0x20000]
assert subprocess.check_output(['fdtget','-t','s',dtb,node,'compatible'],text=True).strip()=='qcom,cmd-db'
header=OUT/'ShengGmuCommandDbSource.h';header.write_text('#include <stdint.h>\n#define SHENG_GMU_COMMAND_DB_BASE UINT64_C(0x81c60000)\n#define SHENG_GMU_COMMAND_DB_BYTES 0x20000u\n')
# Samsung board policy is generated/qualified independently of the reference phone.
assert not (ROOT/'kits/gts9uwifi/ShengGmuVotesSource.h').exists()
(OUT/'ShengGmuVotesSource.h').write_bytes((ROOT/'kits/gts9uwifi/GtsGmuVotes74Source.h').read_bytes())
sources=sorted(K.glob('ArmSmmu4K*.c'))+[A/(n+'.cpp') for n in units]+[ROOT/'kits/gts9uwifi/GtsGmuContext72.cpp',ROOT/'kits/gts9uwifi/GtsGmuResources73.cpp',ROOT/'kits/Sm8550Platform/ShengGmuCommandDb.c',ROOT/'kits/AdrenoFirmware/AdrenoHfiVotes.c',ROOT/'kits/AdrenoFirmware/AdrenoFirmware.c',ROOT/'kits/AdrenoFirmware/AdrenoHfi.c',ROOT/'kits/AdrenoFirmware/AdrenoHfiStartup.c',ROOT/'kits/gts9uwifi/ShengGmuVotes.c',ROOT/'kits/gts9uwifi/GtsGmuStartup74.cpp',ROOT/'kits/gts9uwifi/GtsGmuShared78.cpp',ROOT/'kits/gts9uwifi/GtsRpmhInspect79.cpp',ROOT/'kits/gts9uwifi/GtsRpmhStage80.cpp',ROOT/'kits/gts9uwifi/GtsRpmhVote81.cpp',ROOT/'kits/gts9uwifi/GtsGmuBandwidth83.cpp',ROOT/'kits/gts9uwifi/GtsGmuCold83.cpp',ROOT/'kits/gts9uwifi/GtsGmuGx84.cpp',ROOT/'kits/gts9uwifi/GtsGpuContext85.cpp',ROOT/'kits/gts9uwifi/GtsGpuInit88.cpp',ROOT/'kits/gts9uwifi/GtsGpuRing93.cpp',ROOT/'kits/gts9uwifi/GtsGpuRuntime200.cpp',ROOT/'kits/gts9uwifi/GtsGpuCp94.cpp',ROOT/'kits/gts9uwifi/GtsGpuCopy95.cpp',ROOT/'kits/gts9uwifi/GtsGpuCopy96.cpp',ROOT/'kits/gts9uwifi/GtsGpuIb97.cpp',ROOT/'kits/gts9uwifi/GtsGpuJob98.cpp',ROOT/'kits/gts9uwifi/GtsGpuAbi102.cpp',ROOT/'kits/gts9uwifi/GtsGpuWire103.cpp',ROOT/'kits/gts9uwifi/GtsGpuPublish104.cpp',ROOT/'kits/gts9uwifi/GtsGpuProcess105.cpp',ROOT/'kits/gts9uwifi/GtsGpuClock106.cpp',ROOT/'kits/gts9uwifi/GtsGpuRender107.cpp',ROOT/'kits/gts9uwifi/GtsGpuFirmware86.cpp',ROOT/'kits/AdrenoPM4/AdrenoPM4.c',ROOT/'kits/Sm8550Platform/ShengGmu.c']
compat75=runpy.run_path(str(ROOT/'scripts/gts-gmu-compat75.py'))
compat85=runpy.run_path(str(ROOT/'scripts/gts-gpu-compat85.py'))
objects=[];generated={}
header83=OUT/'ShengGmuSource.h';header83.write_bytes((ROOT/'kits/gts9uwifi/GtsGmuCold83Source.h').read_bytes());generated[str(header83.relative_to(ROOT))]=hashlib.sha256(header83.read_bytes()).hexdigest()
for source in sources:
 original=source
 if source.name=='NativeAdrenoMemory.cpp':
  text=source.read_text()
  zero131='    if(!write_combined) {\n        cleaned=true;'
  assert text.count(zero131)==1
  text=text.replace(zero131,'    { // Publish VM zero-fill before any WC user mapping can coexist.\n        cleaned=true;')
  zero131='if(status==kIOReturnSuccess && descriptor_ && !write_combined && !cleaned)'
  assert text.count(zero131)==1
  text=text.replace(zero131,'if(status==kIOReturnSuccess && descriptor_ && !cleaned)')
  needle='extern "C" unsigned int native_pmap_user_mappings(ppnum_t,void **,uint64_t *,char *) __attribute__((weak_import));'
  assert text.count(needle)==1
  # This profile lacks the optional diagnostic. A null function pointer preserves the caller's guard
  # and removes a direct weak branch that this static Mach-O kernel cannot link to address zero.
  text=text.replace(needle,'using GtsOptionalUserMappings72=unsigned int (*)(ppnum_t,void **,uint64_t *,char *);\nstatic constexpr GtsOptionalUserMappings72 native_pmap_user_mappings=nullptr;')
  source=OUT/'NativeAdrenoMemory.compat72.cpp';source.write_text(text);generated[str(source.relative_to(ROOT))]=hashlib.sha256(source.read_bytes()).hexdigest()
 if original.name=='NativeAdrenoPublish.cpp':
  text=source.read_text();text=text.replace('#include "NativeAdrenoGpuContext.h"','#include "NativeAdrenoGpuContext.h"\n#include <console/serial_protos.h>\n#include "GtsGpuUserPolicy113.h"\nextern "C" void gts_gpu_user_text123(uint32_t);\nextern "C" void gts_runtime_scope127(bool);\nextern "C" void gts_runtime_commit128(void);\nextern "C" void gts_runtime_wait128(uint64_t);\nextern "C" void gts_gpu_user_rpc126(uint32_t,const void *,size_t,size_t,uint32_t,const void *);\nextern "C" bool gts_gpu_user_enabled113(void);\nextern "C" bool gts_scanout_admit143(task_t);\nextern "C" void gts_scanout_bind143(task_t);\nextern "C" bool gts_scanout_task143(void);\nextern "C" void gts_scanout_close143(void);\nextern "C" IOOptionBits native_gop_scanout_options143(void);');text=text.replace('#include "NativeAdrenoGpuContext.h"','#include "NativeAdrenoGpuContext.h"\nextern "C" NativeAdrenoGpuContext *gts_gpu_owner_context104(void);')
  text=text.replace('NativeAdrenoGpuContextObject()','gts_gpu_owner_context104()')
  marker='    if(handler)*handler=nullptr;\n    if(!handler || !g.published)return kIOReturnNotReady;';assert text.count(marker)==1
  text=text.replace(marker,'    if(handler)*handler=nullptr;\n    if(owningTask!=kernel_task){char who[20]={};proc_selfname(who,sizeof who);if(!gtsUserName113(who) || owningTask!=current_task())return kIOReturnUnsupported;if(gtsUserTextType123(type)){if(!gts_gpu_user_enabled113())return kIOReturnNotReady;gts_gpu_user_text123(type);return kIOReturnUnsupported;}if(gtsUserMarker113(type))kprintf("GTSUSER113 marker=%x pid=%d\\n",type&0xffff,proc_selfpid());else if(type==NativeAdrenoHandoffOpenType){if(!gts_scanout_admit143(owningTask))return kIOReturnNotReady;}else if(type!=NativeAdrenoPluginOpenType || !gts_gpu_user_enabled113())return kIOReturnNotReady;limit=GtsUserOpenLimit123;}\n    if(!handler || !g.published)return kIOReturnNotReady;')

  # The qualified resource probe advertises and enforces the same finite VA aperture.
  window125='const uint64_t window=clientWindowBytes(g.input_bits);'
  assert text.count(window125)==1
  text=text.replace(window125,'const uint64_t window=gtsUserName113(name_)?GtsUserVaBytes125:clientWindowBytes(g.input_bits);')

  rpc126='    const IOReturn status=runTimed(method,input,input_size,output,output_size,lockClock);'
  assert text.count(rpc126)==1
  text=text.replace(rpc126,rpc126+'\n    if(!kernel_ && gtsUserName113(name_) && g.ring && g.ring->lastSubmitted()>=23+GtsUserSubmissions121)gts_gpu_user_rpc126(method,input,input_size,output_size,uint32_t(status),output);')


  dispatch127='        status=connection->live_?connection->core_->dispatch(method,input,input_size,output,output_size,&g.clock):kIOReturnNotReady;'
  assert text.count(dispatch127)==1
  text=text.replace(dispatch127,'''        const bool runtime127=!connection->kernel_ && gtsUserName113(connection->name_) && method==NativeAdrenoMethodSubmit && g.ring && g.ring->lastSubmitted()>=119;
        const bool allowed127=!runtime127 || gtsUserMethod113(method,input,input_size,output_size,g.ring->lastSubmitted()-23);
        gts_runtime_scope127(runtime127 && allowed127);
        status=!allowed127?kIOReturnUnsupported:(connection->live_?connection->core_->dispatch(method,input,input_size,output,output_size,&g.clock):kIOReturnNotReady);
        if(runtime127 && !status)gts_runtime_commit128();\n        gts_runtime_scope127(false);''')
  wait128='status=connection->live_?connection->core_->dispatch(method,&poll,sizeof(poll),output,output_size,&g.clock):kIOReturnNotReady;'
  assert text.count(wait128)==2
  text=text.replace(wait128,'''if(!connection->kernel_ && gtsUserName113(connection->name_) && gts_gpu_user_enabled113())gts_runtime_wait128(poll.fence);
                status=connection->live_?connection->core_->dispatch(method,&poll,sizeof(poll),output,output_size,&g.clock):kIOReturnNotReady;
                gts_runtime_scope127(false);''')

  text+="""
// Board qualification entry: reuse the original address-space probe under the service's own gate.
extern "C" IOReturn gts_gpu_process_check105(uint32_t *step,uint32_t *live,uint64_t *before,uint64_t *after) {
 if(!step || !live || !before || !after || !g.published || !g.context || !g.submit || !g.ring || !g.lock)return kIOReturnNotReady;
 IOLockLock(g.lock);*step=0;*before=0;*after=0;*live=g.context->liveVms();
 IOReturn status=kIOReturnBusy;
 if(!*live && !g.submit->outstanding() && !g.ring->outstanding() && g.submit->tableMode()==1){
  *step=1;status=g.context->readTtbr0(before);
  if(!status){*step=2;status=checkCpSwitch();}
  if(!status){*step=3;status=g.context->readTtbr0(after);}
  *live=g.context->liveVms();
  if(!status && (*before!=*after || *live || g.submit->outstanding() || g.ring->outstanding()))status=kIOReturnIOError;
  if(!status)*step=4;
 }
 IOLockUnlock(g.lock);return status;
}
"""

  text+="""
extern "C" IOReturn gts_gpu_render_gate107(unsigned (*work)(void *,NativeAdrenoVm *,NativeAdrenoSubmit *,NativeAdrenoRing *),void *cookie){
 if(!work || !g.published || !g.lock || !g.context || !g.vm || !g.submit || !g.ring)return kIOReturnNotReady;
 IOLockLock(g.lock);IOReturn status=kIOReturnBusy;
 if(!g.context->liveVms() && g.vm->objectCount()==11 && !g.submit->outstanding() && !g.ring->outstanding() && g.ring->lastSubmitted()==14 && g.ring->completedFence()==14){status=work(cookie,g.vm,g.submit,g.ring)?kIOReturnIOError:kIOReturnSuccess;}
 IOLockUnlock(g.lock);return status;
}
"""
  text+='\n#include "GtsGpuProcessRender112.h"\nstatic NativeAdrenoProcessVm *gtsProcessRenderRetained112;\nextern "C" IOReturn gts_gpu_process_render_gate112(unsigned cycle,GtsProcessRenderWork112 work,void *cookie,GtsProcessRenderResult112 *result){\n if(!g.published || !g.lock || !result)return kIOReturnNotReady;\n IOLockLock(g.lock);\n unsigned code=gtsProcessRenderRun112(cycle,work,cookie,g.context,g.vm,g.submit,g.ring,&g.clock,&gtsProcessRenderRetained112,result);\n IOLockUnlock(g.lock);return code?kIOReturnIOError:kIOReturnSuccess;\n}\n'

  needle113='    if(method>=NativeAdrenoHandoffBase && method<=NativeAdrenoHandoffLast)'
  assert text.count(needle113)==1
  text=text.replace(needle113,'    if(!kernel_ && (!gtsUserName113(name_) || !gts_gpu_user_enabled113() || !gtsUserMethod113(method,input,input_size,output_size,g.ring->lastSubmitted()>=23?g.ring->lastSubmitted()-23:~0u)))return kIOReturnUnsupported;\n'+needle113)
  needle113='        memcpy(line,meta->text,n);'
  assert text.count(needle113)==1
  text=text.replace(needle113,needle113+'\n        if(!connection->kernel_ && gtsUserName113(connection->name_))kprintf("GTSUSER113 report pid=%d %.*s\\n",proc_selfpid(),int(n),line);')
  needle113='    IOLockUnlock(g.lock);\n    if(mailbox)mailbox->release();'
  assert text.count(needle113)==1
  text=text.replace(needle113,'    if(!kernel_ && gtsUserName113(name_)){uint64_t ttbr=0;IOReturn read=g.context->readTtbr0(&ttbr);kprintf("GTSUSER113 close status=%x live=%u BOs=%lu child-vms=%u kernel-restored=%u fence=%u/%u read=%x\\n",status,unsigned(live_),core_?core_->liveObjects():0,g.context->liveVms(),!read && ttbr==g.vm->ttbr0(),g.ring->lastSubmitted(),g.ring->completedFence(),read);}\n'+needle113)
  # Mapping-only client: exact bound task, cached bounded descriptor, no VM.
  text=text.replace('connection->setHandoffOnly();','connection->setHandoffOnly();gts_scanout_bind143(owningTask);')
  text=text.replace('if(!live_ && !handoffOnly_)return kIOReturnNotReady;','if(!handoffOnly_ || !gts_scanout_task143())return kIOReturnNotReady;')
  text=text.replace('*options=kIOMapAnywhere|kIOMapInhibitCache;   /* firmware framebuffer: device memory, never cached by the CPU */','*options=native_gop_scanout_options143(); /* match existing GOP cache attributes */')
  marker='    dropViews(0);\n    IOLockLock(g.lock);';assert text.count(marker)==1
  text=text.replace(marker,'    if(handoffOnly_)gts_scanout_close143();\n'+marker)
  marker='    dropViews(0);\n    if(views_)';assert text.count(marker)==1
  text=text.replace(marker,'    if(handoffOnly_)gts_scanout_close143();\n'+marker)
  marker='    if(!kernel_ && (!gtsUserName113(name_)';assert text.count(marker)==1
  text=text.replace(marker,'    if(handoffOnly_) {if(!gts_scanout_task143() || method!=NativeAdrenoHandoffBase || input_size || output_size!=40)return kIOReturnUnsupported;return native_gop_handoff_call(0,current_task(),input,input_size,output,output_size);}\n'+marker)

  text=runpy.run_path(str(ROOT/'scripts/gts-runtime200.py'))['publish200'](text)
  text=runpy.run_path(str(ROOT/'scripts/gts-desktop-compat144.py'))['publisher144'](text)
  text+='\n#include "GtsGpuUserGate113.h"\n'
  source=OUT/'NativeAdrenoPublish.compat104.cpp';source.write_text(text);generated[str(source.relative_to(ROOT))]=hashlib.sha256(source.read_bytes()).hexdigest()
 if original.name=='NativeAdrenoUserClient.cpp':
  text=runpy.run_path(str(ROOT/'scripts/gts-runtime200.py'))['userclient200'](source.read_text())
  source=OUT/'NativeAdrenoUserClient.compat102.cpp';source.write_text(text);generated[str(source.relative_to(ROOT))]=hashlib.sha256(source.read_bytes()).hexdigest()

 if original.name=='NativeAdrenoRing.cpp':
  text=runpy.run_path(str(ROOT/'scripts/gts-runtime200.py'))['ring200'](source.read_text())
  source=OUT/'NativeAdrenoRing.compat200.cpp';source.write_text(text);generated[str(source.relative_to(ROOT))]=hashlib.sha256(source.read_bytes()).hexdigest()
 if original.name in ('NativeAdrenoGmuMemory.cpp','NativeAdrenoGmuContext.cpp'):
  transform=compat75['memory75' if original.name=='NativeAdrenoGmuMemory.cpp' else 'context75']
  source=OUT/(original.stem+'.compat75.cpp');source.write_text(transform(original.read_text()));generated[str(source.relative_to(ROOT))]=hashlib.sha256(source.read_bytes()).hexdigest()
 if original.name=='NativeAdrenoGpuContext.cpp':
  source=OUT/'NativeAdrenoGpuContext.compat85.cpp';source.write_text(runpy.run_path(str(ROOT/'scripts/gts-runtime200.py'))['context200'](original.read_text()));generated[str(source.relative_to(ROOT))]=hashlib.sha256(source.read_bytes()).hexdigest()
 r=c if source.suffix=='.c' else cpp;args=r['arguments'];obj=OUT/(source.stem+'.o');cmd=[];i=0
 while i<len(args):
  v=args[i]
  if v==r['file']:cmd.append(str(source))
  elif v in ('-o','-MF','-MT','-MJ'):
   if v=='-o':cmd+=['-o',str(obj)]
   i+=1
  elif v=='-Xclang' and args[i+1].startswith('-W'):i+=1
  elif not v.startswith('-W') and v not in ('-MD','-MP'):cmd.append(v)
  i+=1
 cmd+=['-I',str(OUT),'-I',str(ROOT/'kits/gts9uwifi'),'-I',str(ROOT/'kits/Sm8550Platform'),'-I',str(ROOT/'kits/AdrenoFirmware'),'-I',str(A),'-I',str(K),'-I',str(ROOT/'kits/AdrenoPM4'),'-I',str(ROOT/'.cache/xnu-work/osfmk'),'-mgeneral-regs-only','-Wall','-Wextra','-Werror','-Wno-unused-parameter','-Wno-unnecessary-virtual-specifier','-Wno-c99-designator','-Wno-reorder-init-list','-Wno-deprecated-enum-enum-conversion','-Wno-missing-designated-field-initializers']
 result=subprocess.run(cmd,cwd=r['directory'],capture_output=True,text=True)
 (OUT/(source.stem+'.log')).write_text(result.stdout+result.stderr)
 if result.returncode:raise SystemExit(str(source)+'\n'+result.stderr[-5000:])
 objects.append(obj)
report=dict(objects=[str(o.relative_to(ROOT)) for o in objects],source_sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources+[ROOT/'kits/gts9uwifi/GtsGpuClock106.h',ROOT/'kits/gts9uwifi/GtsGpuRender107.h',ROOT/'kits/gts9uwifi/GtsGpuRenderAssets107.h',ROOT/'kits/gts9uwifi/GtsGpuProcessRender112.h',ROOT/'kits/gts9uwifi/GtsGpuUserPolicy113.h',ROOT/'kits/gts9uwifi/GtsGpuUserGate113.h']},generated_sha256=generated,command_db=dict(base=reg[1],bytes=reg[3],dtb_sha256=hashlib.sha256(dtb.read_bytes()).hexdigest(),header_sha256=hashlib.sha256(header.read_bytes()).hexdigest()),optional_imports_absent=['native_pmap_user_mappings'],service_linked=False,firmware_started=False,hardware=False)
(OUT/'build-report.json').write_text(json.dumps(report,indent=2)+'\n')
print('GMU72: official GMU context objects built; no accelerator/service publication')
