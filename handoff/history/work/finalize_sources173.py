from pathlib import Path
C=Path(__file__).resolve().parents[1];D=Path.home()/'unixnu-work/UniXNU-gts9uwifi';M=D.parent/'QcomXnuUsbDebug'
p=D/'package/AudioProbe.cpp';s=p.read_text();s=s.replace('''        for(unsigned group=0;group<5 && ok;++group){Cs35Step steps[4];Cs35Run run;
''','''        const bool liveOnly=strcmp(phase,"playing")==0;
        if(liveOnly) {
            const Cs35Step steps[4]={{Cs35Read,0xe090,0,0},{Cs35Read,0xe098,0,0},{Cs35Read,0xe0d4,0,0},{Cs35Read,0xe018,0,0}};Cs35Run run;
            ok=runProgram(amp,steps,4,run);
            if(ok){values[13]=run.reads[0];values[14]=run.reads[1];values[15]=run.reads[2];values[17]=run.reads[3];}
        }
        for(unsigned group=0;!liveOnly && group<5 && ok;++group){Cs35Step steps[4];Cs35Run run;
''')
s=s.replace('''        kprintf("GTSAMP173 run=''', '''        if(!liveOnly)kprintf("GTSAMP173 run=''')
p.write_text(s)
# Align a stale test-only status buffer fixture with its existing2048-byte ABI.
p=M/'tests/test_usb_control.c';s=p.read_text().replace('SXNU_CONTROL_REPLY_BYTES == 512u','SXNU_CONTROL_REPLY_BYTES == 2048u').replace('512-byte status reply','2048-byte status reply');p.write_text(s)
print('PASS173 shortened playing-time I2C diagnostics; existing2048-byte control fixture synchronized')
