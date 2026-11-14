// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
// Included in the board-generated publisher translation unit: uses its original service lock.
extern "C" void gts_desktop_publish144(void);
static bool gtsDesktopScope144;
extern "C" void gts_desktop_scope144(bool active){gtsDesktopScope144=active;}
static bool gtsUserEnabled113;
extern "C" bool gts_gpu_user_enabled113(void){return __atomic_load_n(&gtsUserEnabled113,__ATOMIC_ACQUIRE);}
extern "C" IOReturn gts_gpu_runtime_install200(NativeAdrenoGpuContext *,NativeAdrenoSubmit *,NativeAdrenoRing *);
extern "C" void gts_gpu_user_enable113(void){
 IOLockLock(g.lock);uint64_t ttbr=0;
 bool valid=g.published && g.context && !g.context->liveVms() && g.vm && g.vm->objectCount()==11 && g.submit && g.submit->tableMode()==1 && !g.submit->outstanding() && g.ring && !g.ring->outstanding() && !g.ring->poisoned() && g.ring->lastSubmitted()==23 && g.ring->completedFence()==23 && !g.context->readTtbr0(&ttbr) && ttbr==g.vm->ttbr0();
 IOLockUnlock(g.lock);
 if(valid)valid=!gts_gpu_runtime_install200(g.context,g.submit,g.ring);
 IOLockLock(g.lock);
 __atomic_store_n(&gtsUserEnabled113,valid,__ATOMIC_RELEASE);
 kprintf("GTSUSER113 ready=%u prerequisite=v112-real-child-render-PASS user-process=gtsgpuprobe113 Metal=0\n",unsigned(valid));IOLockUnlock(g.lock);if(valid)gts_desktop_publish144();
}

// A bounded text stream for the already-qualified exact owner/current_task.
// Markers return before client allocation: they never use a VM or an open slot.
extern "C" void gts_gpu_user_text123(uint32_t type) {
 static char text[256];static unsigned used,lines;static int owner;static bool truncated;
 const int pid=proc_selfpid();if(pid<=0)return;
 IOLockLock(g.lock);
 if(type==0x41477ff0u) {
  if(!owner || owner==pid){owner=pid;used=0;truncated=false;text[0]=0;}
 } else if(owner==pid && type==0x41477ff1u) {
  if(lines<1024){kprintf("GTSFRONT123 pid=%d %s%s\n",pid,text,truncated?" [truncated]":"");++lines;}
  owner=0;used=0;text[0]=0;truncated=false;
 } else if(owner==pid && type>=0x41477020u && type<=0x4147707eu) {
  if(used<sizeof(text)-1){text[used++]=char(type&0xff);text[used]=0;}else truncated=true;
 }
 IOLockUnlock(g.lock);
}

// Bounded, read-only RPC outcome trace. The caller filters to the exact owner
// after qualification; successful cleanup and metadata traffic do not hide errors.
extern "C" void gts_gpu_user_rpc126(uint32_t method,const void *input,size_t in,size_t out,uint32_t status,const void *output) {
 if(!status && (method==NativeAdrenoMethodBoFree || method==NativeAdrenoMethodWaitFence || method==NativeAdrenoMethodSetMetadata || method==NativeAdrenoMethodBoCpuUnmap))return;
 static uint32_t reports;uint32_t n=__atomic_fetch_add(&reports,1,__ATOMIC_RELAXED);if(n>=128)return;
 uint64_t request0=0,request1=0;
 if(method==NativeAdrenoMethodBoAlloc && input && in==sizeof(NativeAdrenoAbiBoAlloc)){const auto &value=*static_cast<const NativeAdrenoAbiBoAlloc *>(input);request0=value.bytes;request1=value.contiguous;}
 if(method==NativeAdrenoMethodBoMap && input && in==sizeof(NativeAdrenoAbiBoMap)){const auto &value=*static_cast<const NativeAdrenoAbiBoMap *>(input);request0=value.iova;request1=value.permissions;}
 uint64_t faults=0,suspends=0;bool sample=method==NativeAdrenoMethodGetStatus && !status && output && out==sizeof(NativeAdrenoAbiStatus);
 if(sample){NativeAdrenoAbiStatus value;memcpy(&value,output,sizeof value);faults=value.faults;suspends=value.suspends;}
 kprintf("GTSABI126 pid=%d method=%u status=%x in=%lu out=%lu request0=%llx request1=%llx sample=%u faults=%llu suspends=%llu\n",proc_selfpid(),method,status,(unsigned long)in,(unsigned long)out,(unsigned long long)request0,(unsigned long long)request1,unsigned(sample),(unsigned long long)faults,(unsigned long long)suspends);
}

// The service lock serializes admission, native execution and this short scope.
static bool gtsRuntimeScope127;
static uint32_t gtsRuntimeFence127,gtsRuntimeWptr127;
// Only the publisher's validated, locked desktop dispatch can select this
// framing for ordinary fence numbers. Preserve the existing probe window.
extern "C" bool gts_runtime_framing154(uint32_t fence) {
 return (fence>=120 && fence<=127) || (gtsDesktopScope144 && gtsRuntimeScope127 && fence>=24);
}
extern "C" void gts_runtime_scope127(bool active) {
 gtsRuntimeScope127=active;gtsRuntimeFence127=0;gtsRuntimeWptr127=~0u;
}
extern "C" void gts_runtime_arm127(uint32_t number,uint32_t end) {
 if(gtsRuntimeScope127 && (gtsDesktopScope144?number>=24:(number>=120 && number<=127)) && end<8192){gtsRuntimeFence127=number;gtsRuntimeWptr127=end;}
}
extern "C" bool gts_runtime_write127(uint32_t reg,uint32_t value) {
 return gtsRuntimeScope127 && (gtsDesktopScope144?gtsRuntimeFence127>=24:(gtsRuntimeFence127>=120 && gtsRuntimeFence127<=127)) && reg==0x807 && value==gtsRuntimeWptr127;
}

// A successful bounded submission keeps only its committed pointer for waits.
// The service lock protects these values and the short retry authorization.
static uint32_t gtsCommittedFence128,gtsCommittedWptr128;
extern "C" void gts_runtime_commit128(void) {
 if(gtsRuntimeScope127 && (gtsDesktopScope144?gtsRuntimeFence127>=24:(gtsRuntimeFence127>=120 && gtsRuntimeFence127<=127)) && gtsRuntimeWptr127<8192){gtsCommittedFence128=gtsRuntimeFence127;gtsCommittedWptr128=gtsRuntimeWptr127;}
}
extern "C" void gts_runtime_wait128(uint64_t fence) {
 gts_runtime_scope127(false);
 if((gtsDesktopScope144?fence>=24:(fence>=120 && fence<=127)) && fence==gtsCommittedFence128 && gtsCommittedWptr128<8192){gtsRuntimeScope127=true;gtsRuntimeFence127=(uint32_t)fence;gtsRuntimeWptr127=gtsCommittedWptr128;}
}

// One mapping-only connection after completed composition. It has no GPU VM,
// queue or submit methods; bind its exact task only after the native open.
static task_t gtsScanoutTask143;
extern "C" bool gts_scanout_admit143(task_t task) {
 IOLockLock(g.lock);
 bool allowed=task==current_task() && gts_gpu_user_enabled113() && !__atomic_load_n(&gtsScanoutTask143,__ATOMIC_ACQUIRE);
 IOLockUnlock(g.lock);return allowed;
}
extern "C" void gts_scanout_bind143(task_t task) {
 task_reference(task);__atomic_store_n(&gtsScanoutTask143,task,__ATOMIC_RELEASE);
}
extern "C" bool gts_scanout_task143(void) {return __atomic_load_n(&gtsScanoutTask143,__ATOMIC_ACQUIRE)==current_task();}
extern "C" void gts_scanout_close143(void) {task_t task=__atomic_exchange_n(&gtsScanoutTask143,(task_t)nullptr,__ATOMIC_ACQ_REL);if(task)task_deallocate(task);}
