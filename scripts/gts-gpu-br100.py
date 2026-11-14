def ring100(text):
 text='extern "C" bool gts_runtime_framing154(unsigned);\n'+text
 # Board diagnostic policy: CP init disabled concurrent binning. Keep BR-only until BV startup/security is qualified.
 text=text.replace('RingFramedFenceWords = 31,','RingFramedFenceWords = 7,')
 text=text.replace('br=RingSyncThreads|RingThreadBr,syncBoth=RingSyncThreads|RingThreadBoth,both=RingThreadBoth,marker=0x101','br=RingSyncThreads|(1u<<27)|RingThreadBr,syncBoth=RingSyncThreads|(1u<<27)|RingThreadBr,both=(1u<<27)|RingThreadBr,marker=0x101')
 # Use the original A7xx fence for Turnip submissions.
 a=text.index('    const uint32_t mask=',text.index('IOReturn NativeAdrenoRing::emitFramedFence(uint32_t at,uint32_t seqno,uint32_t *end,bool yield)'))
 z=text.index('\nIOReturn NativeAdrenoRing::attach(',a)
 body=text[a:z]
 text=text[:a]+"    if(yield || stamps_ || table_pending_ || preempt_)return poison();\n    if(!gts_runtime_framing154(seqno))return emitFence(at,seqno,end);\n"+body+text[z:]
 # Size reservation must agree with the runtime fence, including wrap checks.
 text=text.replace('RingFramedFenceWords = 7,','RingFramedFenceWords = 31,')
 reservation='+(table?RingTableWords:0)+RingFramedFenceWords+'
 assert text.count(reservation)==1
 text=text.replace(reservation,'+(table?RingTableWords:0)+(gts_runtime_framing154(number)?RingFramedFenceWords:7u)+')
 # Runtime commands must enter with the reference BR/BV sync values. Earlier
 # fixed bring-up jobs preserve the already-tested serial sequence exactly.
 old='br=RingSyncThreads|(1u<<27)|RingThreadBr,syncBoth=RingSyncThreads|(1u<<27)|RingThreadBr,both=(1u<<27)|RingThreadBr,marker=0x101'
 new='br=RingSyncThreads|(runtime?0u:(1u<<27))|RingThreadBr,syncBoth=RingSyncThreads|(runtime?RingThreadBoth:((1u<<27)|RingThreadBr)),both=(runtime?RingThreadBoth:((1u<<27)|RingThreadBr)),marker=0x101'
 assert text.count(old)==1
 text=text.replace(old,new)
 anchor='    const uint32_t br=RingSyncThreads'
 assert text.count(anchor)==1
 text=text.replace(anchor,'    const bool runtime=gts_runtime_framing154(number);\n'+anchor)
 # Samsung110: only after successful PAS authentication, issue the privileged secure-mode packet in the kernel RB, before the first render IB.
 text='extern "C" bool gts_gpu_zap_ready110(void) __attribute__((weak));\n'+text
 a=text.index('IOReturn NativeAdrenoRing::emitPrologue(');z=text.index('/* Writes the timestamp fence',a);pro=text[a:z]
 pro=pro.replace('uint32_t words[RingPrologueWords+RingResetWords+RingTableWords+RingStampWords+RingPseudoWords]={0};','const bool secure110=seqno_==14 && gts_gpu_zap_ready110 && gts_gpu_zap_ready110();\n    uint32_t words[RingPrologueWords+RingResetWords+RingTableWords+RingStampWords+RingPseudoWords+2]={0};')
 pro=pro.replace('const uint32_t count=RingPrologueWords+', 'const uint32_t count=(secure110?2:0)+RingPrologueWords+')
 pro=pro.replace('size_t n=packet(words,0,RingThreadControl,&br,1);','size_t n=0;if(secure110){const uint32_t unsecure=0;n=packet(words,0,0x66,&unsecure,1);if(n!=2)return poison();}\n    n=packet(words,n,RingThreadControl,&br,1);')
 assert 'secure110?2:0' in pro and '0x66,&unsecure' in pro
 text=text[:a]+pro+text[z:]
 return text
