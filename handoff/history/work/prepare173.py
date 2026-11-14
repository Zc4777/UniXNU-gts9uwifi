from pathlib import Path
import hashlib,json,shutil
C=Path(__file__).resolve().parents[1]
R=C/'work/audio-path-v173'
D=Path.home()/'unixnu-work/UniXNU-gts9uwifi'
P=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-11/f-tab-s9-ultra-wifi/work/audio-asp-v172')
for n in ['sources','kernel','metadata','tests','logs','backups','references']:(R/n).mkdir(parents=True,exist_ok=True)
for n in ['AudioProbe.cpp','GtsAudioStart170.cpp']:
    src=D/'package'/n
    assert src.read_bytes()==(P/'sources'/n).read_bytes(), 'source drift: '+n
    shutil.copyfile(src,R/'backups'/n)
for n in ['payload.img','checks.json']:shutil.copyfile(P/'metadata'/n,R/'metadata'/n)
shutil.copyfile(C/'work/serial-v172-review.bin',R/'logs/v172-runtime.bin')
s=(D/'package/AudioProbe.cpp').read_text()
s=s.replace('bool running, statusRead, tone;', '''bool running, statusRead, tone;
    uint32_t diagRun173, diagSent173, diagNonzero173, diagLastPeak173, diagMaxPeak173, diagErrors173;
    uint32_t diagPathSamples173;''')
# Counters are updated by the audio thread from the exact buffer sent to ADSP.
needle='    cacheClean(dst, kPeriodBytes);'
assert s.count(needle)==1
s=s.replace(needle,'''    uint32_t peak173=0;
    for (unsigned i=0;i<kPeriodFrames*kChannels;++i) {
        const int32_t v=dst[i];const uint32_t a=v<0?(uint32_t)-v:(uint32_t)v;
        if(a>peak173)peak173=a;
    }
    gAudio.diagLastPeak173=peak173;
    if(peak173>gAudio.diagMaxPeak173)gAudio.diagMaxPeak173=peak173;
'''+needle)
needle='    native_audio_stats[4] = native_audio_stats[4] + 1;'
assert s.count(needle)==1
s=s.replace(needle,needle+'''
    ++gAudio.diagSent173;
    if(peak173)++gAudio.diagNonzero173;''')
needle='        if (a.status) native_audio_stats[1] = (int32_t)a.status;'
assert s.count(needle)==1
s=s.replace(needle,'''        if (a.status) {native_audio_stats[1] = (int32_t)a.status;++gAudio.diagErrors173;}''')
# Read current status separately from sticky event history. Never clear IRQs.
a=s.index('void readAmpPath172() {');z=s.index('\nbool powerUpAmps()',a)
s=s[:a]+'''void readAmpPath173(const char *phase) {
    if(gAudio.diagPathSamples173>=8)return;
    ++gAudio.diagPathSamples173;
    const uint32_t regs[20]={0x2014,0x2018,0x201c,0x2c04,0x2c0c,
        0x4800,0x4804,0x4808,0x4820,0x4840,0x4c00,0x7000,0x7800,
        0xe090,0xe098,0xe0d4,0xe010,0xe018,0xe054,0x6400};
    for(unsigned amp=0;amp<CS35_AMPS;++amp) {
        uint32_t values[20]={};bool ok=true;
        for(unsigned group=0;group<5 && ok;++group){Cs35Step steps[4];Cs35Run run;
            for(unsigned i=0;i<4;++i)steps[i]={Cs35Read,regs[group*4+i],0,0};
            ok=runProgram(amp,steps,4,run);if(ok)for(unsigned i=0;i<4;++i)values[group*4+i]=run.reads[i];}
        const uint32_t liveFault=(values[13]&CS35_EINT1_ERRORS)|(values[14]&CS35_EINT3_ERRORS)|(values[15]&CS35_EINT18_ERRORS);
        kprintf("GTSAMP173 run=%u phase=%s address=%x io=%u global=%x blocks=%x blocks2=%x refclk=%x fs=%x rx=%x bclk=%x format=%x slots=%x word=%x source=%x pcm=%x gain=%x hvlv=%x\\n",
            gAudio.diagRun173,phase,0x30u+amp,ok,values[0],values[1],values[2],values[3],values[4],values[5],values[6],values[7],values[8],values[9],values[10],values[11],values[12],values[19]);
        kprintf("GTSCLK173 run=%u phase=%s address=%x io=%u sts1=%x sts3=%x sts18=%x pll-live=%u pll-history=%u live-fault=%x eint1=%x eint3=%x eint18=%x\\n",
            gAudio.diagRun173,phase,0x30u+amp,ok,values[13],values[14],values[15],ok?!!(values[14]&CS35_EINT3_PLL_LOCK):0,ok?!!(values[17]&CS35_EINT3_PLL_LOCK):0,liveFault,values[16],values[17],values[18]);
    }
    // All four pins are already mapped by setupPins. Observe the GPIO input
    // sense while they remain in LPASS alternate function; no pin writes here.
    uint32_t changes[4]={},ones[4]={},prev=0;
    for(unsigned i=0;i<1024;++i){uint32_t value=0;
        for(unsigned p=0;p<4;++p)if(rd32(gAudio.pins[2+p].va,4)&1)value|=1u<<p;
        for(unsigned p=0;p<4;++p){ones[p]+=(value>>p)&1;if(i && ((value^prev)&(1u<<p)))++changes[p];}
        prev=value;IODelay(1+i%3);
    }
    kprintf("GTSPINS173 run=%u phase=%s samples=1024 change-clk-ws-d0-d1=%u/%u/%u/%u high=%u/%u/%u/%u ctl=%x/%x/%x/%x\\n",
        gAudio.diagRun173,phase,changes[0],changes[1],changes[2],changes[3],ones[0],ones[1],ones[2],ones[3],
        rd32(gAudio.pins[2].va,0),rd32(gAudio.pins[3].va,0),rd32(gAudio.pins[4].va,0),rd32(gAudio.pins[5].va,0));
}
'''+s[z:]
s=s.replace('    if(!powerUpAmps()) {graphs(AR_OP_GRAPH_STOP);powerDownAmps();fail(61);return;}\n    readAmpPath172();', '''    ++gAudio.diagRun173;
    gAudio.diagSent173=gAudio.diagNonzero173=gAudio.diagLastPeak173=gAudio.diagMaxPeak173=gAudio.diagErrors173=0;
    if(!powerUpAmps()) {readAmpPath173("failed-start");graphs(AR_OP_GRAPH_STOP);powerDownAmps();fail(61);return;}
    readAmpPath173("start");''')
s=s.replace('readAmpStatus(); gAudio.statusRead = true;', 'readAmpStatus(); readAmpPath173("playing"); gAudio.statusRead = true;')
s=s.replace('sample,gAudio.running,gAudio.want,native_audio_stats[4]', 'sample,gAudio.running,gAudio.want,native_audio_stats[4]')
needle='    kprintf("GTSPCM172 sample='
assert needle in s
idx=s.index(needle)
# Preserve the old periodic format, add measurements that reset on every start.
end=s.index('\n}',idx)
s=s[:end]+'''
    kprintf("GTSPCM173 sample=%u run=%u sent-run=%u nonzero-run=%u last-peak=%u max-peak=%u done-errors=%u dsp-status=%d i2c-errors=%d\\n",
        sample,gAudio.diagRun173,gAudio.diagSent173,gAudio.diagNonzero173,gAudio.diagLastPeak173,gAudio.diagMaxPeak173,gAudio.diagErrors173,native_audio_stats[1],native_audio_stats[13]);
'''+s[end:]
(D/'package/AudioProbe.cpp').write_text(s)
assert 'readAmpPath172' not in s
# Preserve exact hardware initialization and data-line setting from172.
for n in ['GtsCs35l45.c','GtsCs35l45.h','ShengAudioReach.c','GtsGoodixHid.cpp','AdspProbe.cpp']:
    assert (D/'package'/n).read_bytes()==(P/'sources'/n).read_bytes(),n
    shutil.copyfile(D/'package'/n,R/'sources'/n)
shutil.copyfile(D/'package/AudioProbe.cpp',R/'sources/AudioProbe.cpp')
print('PASS173 bounded read-only live amp/pin diagnostics and per-run submitted PCM counters staged')
