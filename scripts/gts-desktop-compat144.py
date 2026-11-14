"""Board adapter: only backboardd gains the normal native desktop path."""
def publisher144(text):
 def replace(a,b):
  nonlocal text
  assert text.count(a)==1,a
  text=text.replace(a,b)
 replace('#include "GtsGpuUserPolicy113.h"','#include "GtsGpuUserPolicy113.h"\n#include "GtsDesktopPolicy144.h"\nextern "C" void gts_desktop_scope144(bool);\nextern "C" void native_gop_desktop_close144(void);')
 a=text.index('    if(owningTask!=kernel_task){char who[20]');z=text.index('\n    if(!handler || !g.published)',a)
 text=text[:a]+'''    if(owningTask!=kernel_task) {
        char who[20]={};proc_selfname(who,sizeof who);
        if((!gtsUserName113(who)&&!gtsMetalClientName157(who)) || owningTask!=current_task())return kIOReturnUnsupported;
        if(gtsUserTextType123(type)){if(!gts_gpu_user_enabled113())return kIOReturnNotReady;gts_gpu_user_text123(type);return kIOReturnUnsupported;}
        if(gtsUserMarker113(type))kprintf("GTSUSER113 marker=%x pid=%d\\n",type&0xffff,proc_selfpid());
        else if(type==NativeAdrenoHandoffOpenType){if(!gtsDesktopName144(who)||!gts_scanout_admit143(owningTask))return kIOReturnNotReady;}
        else if(type!=NativeAdrenoPluginOpenType || !gts_gpu_user_enabled113())return kIOReturnNotReady;
        limit=gtsMetalClientName157(who)?8:GtsUserOpenLimit123;
    }'''+text[z:]
 replace('gtsUserName113(name_)?GtsUserVaBytes125:clientWindowBytes(g.input_bits)','gtsMetalClientName157(name_)?GtsDesktopVa144:gtsUserName113(name_)?GtsUserVaBytes125:clientWindowBytes(g.input_bits)')
 replace('if(handoffOnly_) {if(!gts_scanout_task143() || method!=NativeAdrenoHandoffBase || input_size || output_size!=40)return kIOReturnUnsupported;return native_gop_handoff_call(0,current_task(),input,input_size,output,output_size);}', '''if(handoffOnly_) {
        if(!gts_scanout_task143())return kIOReturnNotPermitted;
        bool wire=(method==NativeAdrenoHandoffBase&&!input_size&&output_size==40) || (method==NativeAdrenoHandoffBase+2&&input&&input_size==8&&output_size==48) || (method==NativeAdrenoHandoffBase+3&&input&&input_size==16&&!output_size);
        return wire?native_gop_handoff_call(method-NativeAdrenoHandoffBase,current_task(),input,input_size,output,output_size):kIOReturnUnsupported;
    }''')
 replace('if(!kernel_ && (!gtsUserName113(name_) || !gts_gpu_user_enabled113() || !gtsUserMethod113(method,input,input_size,output_size,g.ring->lastSubmitted()>=23?g.ring->lastSubmitted()-23:~0u)))return kIOReturnUnsupported;', '''if(!kernel_) {
        if(!gts_gpu_user_enabled113())return kIOReturnNotReady;
        if(gtsMetalClientName157(name_)){if(!gtsDesktopMethod144(method,input,input_size,output_size))return kIOReturnUnsupported;}
        else if(!gtsUserName113(name_) || !gtsUserMethod113(method,input,input_size,output_size,g.ring->lastSubmitted()>=23?g.ring->lastSubmitted()-23:~0u))return kIOReturnUnsupported;
    }''')
 replace('        const bool allowed127=!runtime127 || gtsUserMethod113(method,input,input_size,output_size,g.ring->lastSubmitted()-23);', '''        const bool desktop144=!connection->kernel_&&gtsMetalClientName157(connection->name_)&&method==NativeAdrenoMethodSubmit;
        const bool allowed127=desktop144?gtsDesktopMethod144(method,input,input_size,output_size):!runtime127 || gtsUserMethod113(method,input,input_size,output_size,g.ring->lastSubmitted()-23);
        gts_desktop_scope144(desktop144&&allowed127);''')
 replace('gts_runtime_scope127(runtime127 && allowed127);','gts_runtime_scope127((runtime127||desktop144) && allowed127);')
 replace('if(runtime127 && !status)gts_runtime_commit128();','if((runtime127||desktop144) && !status)gts_runtime_commit128();')
 replace('        gts_runtime_scope127(false);\n    }\n    if(lockClock)', '        gts_runtime_scope127(false);gts_desktop_scope144(false);\n    }\n    if(lockClock)') if '        gts_runtime_scope127(false);\n    }\n    if(lockClock)' in text else None
 # End of the dispatch scope, independent of surrounding diagnostic code.
 text=text.replace('gts_runtime_commit128();\n        gts_runtime_scope127(false);','gts_runtime_commit128();\n        gts_runtime_scope127(false);gts_desktop_scope144(false);')
 needle='if(!connection->kernel_ && gtsUserName113(connection->name_) && gts_gpu_user_enabled113())gts_runtime_wait128(poll.fence);'
 assert text.count(needle)==2
 text=text.replace(needle,'gts_desktop_scope144(!connection->kernel_&&gtsMetalClientName157(connection->name_));\n                if(!connection->kernel_ && (gtsUserName113(connection->name_)||gtsMetalClientName157(connection->name_)) && gts_gpu_user_enabled113())gts_runtime_wait128(poll.fence);')
 text=text.replace('                gts_runtime_scope127(false);','                gts_runtime_scope127(false);gts_desktop_scope144(false);')
 text=text.replace('if(handoffOnly_)gts_scanout_close143();','if(handoffOnly_){native_gop_desktop_close144();gts_scanout_close143();}')
 replace('if(!kernel_ && gtsUserName113(name_) && g.ring && g.ring->lastSubmitted()>=23+GtsUserSubmissions121)gts_gpu_user_rpc126',
         '''if(!kernel_ && gtsUserName113(name_) && g.ring && g.ring->lastSubmitted()>=23+GtsUserSubmissions121)gts_gpu_user_rpc126''')
 needle='    if(NativeAdrenoCallRec *ring=native_adreno_call_ring)'
 replace(needle, '''    if(!kernel_ && gtsMetalClientName157(name_)) {
        static uint32_t submits155, failures155;
        const uint64_t elapsed=microseconds(entered,mach_absolute_time());
        if(method==NativeAdrenoMethodSubmit) {
            const uint32_t n=__atomic_add_fetch(&submits155,1,__ATOMIC_RELAXED);
            if(input && input_size==sizeof(NativeAdrenoAbiSubmit)) {
                const auto &request=*static_cast<const NativeAdrenoAbiSubmit *>(input);
                uint32_t bad=UINT32_MAX;const uint32_t legacy=gtsSubmitLegacy204(request,&bad);
                if(legacy) {
                    static uint32_t reports204;const uint32_t report=__atomic_add_fetch(&reports204,1,__ATOMIC_RELAXED);
                    if(report<=8 || !(report%120) || status) {
                        NativeAdrenoAbiSubmitBuffer entry{};
                        if(bad<NativeAdrenoAbiMaxBuffers)entry=request.buffers[bad];
                        kprintf("GTSADMIT204 pid=%d n=%u count=%u legacy-flags=%x bad=%u handle=%llx iova=%llx bytes=%llu wait-ns=%llu native-status=%x\\n",
                            proc_selfpid(),n,request.buffer_count,legacy,bad,(unsigned long long)entry.handle,
                            (unsigned long long)entry.iova,(unsigned long long)entry.bytes,
                            (unsigned long long)request.wait_timeout_ns,status);
                    }
                }
            }
            if(n<=4 || !(n%120) || status) {
                kprintf("GTSDESKTOP161 pid=%d submit=%u status=%x us=%llu lock-us=%llu\\n",proc_selfpid(),n,status,(unsigned long long)elapsed,(unsigned long long)microseconds(0,lockClock[LockWaited]));
                if(input && input_size==sizeof(NativeAdrenoAbiSubmit)) {
                    const auto &request=*static_cast<const NativeAdrenoAbiSubmit *>(input);
                    uint64_t total=0,largest=0;uint32_t large=0;
                    for(unsigned i=0;i<request.buffer_count && i<NativeAdrenoAbiMaxBuffers;++i) {
                        const uint64_t bytes=request.buffers[i].bytes;
                        if(bytes>largest)largest=bytes;
                        if(bytes>1048576)++large;
                        total=bytes>UINT64_MAX-total?UINT64_MAX:total+bytes;
                    }
                    kprintf("GTSSUBMIT202 pid=%d n=%u count=%u bytes=%llu largest=%llu old-single-cap=%u old-total-cap=%u wait-ns=%llu status=%x\\n",
                        proc_selfpid(),n,request.buffer_count,(unsigned long long)total,(unsigned long long)largest,
                        large,unsigned(total>4194304),(unsigned long long)request.wait_timeout_ns,status);
                }
            }
        }
        if(status && !(method==NativeAdrenoMethodWaitFence && status==kIOReturnTimeout)) {
            const uint32_t n=__atomic_add_fetch(&failures155,1,__ATOMIC_RELAXED);
            if(n<=32 || !(n%120)) {
                uint64_t arg0=0,arg1=0;
                if(input && input_size>=sizeof(arg0))memcpy(&arg0,input,sizeof(arg0));
                if(method==NativeAdrenoMethodBoMap && input && input_size==sizeof(NativeAdrenoAbiBoMap))arg1=static_cast<const NativeAdrenoAbiBoMap*>(input)->iova;
                if(method==NativeAdrenoMethodBoImport && input && input_size==sizeof(NativeAdrenoAbiBoImport))arg1=static_cast<const NativeAdrenoAbiBoImport*>(input)->bytes;
                kprintf("GTSDESKTOP161 pid=%d failure=%u method=%u status=%x us=%llu arg0=%llx arg1=%llx\\n",proc_selfpid(),n,method,status,(unsigned long long)elapsed,(unsigned long long)arg0,(unsigned long long)arg1);
            }
        }
    }
'''+needle)
 return text
