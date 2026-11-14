from pathlib import Path
import shutil,hashlib,json
C=Path(__file__).resolve().parents[1];R=C/'work/charge-only-v174';R.mkdir(exist_ok=True)
for n in ['kernel','metadata','tests','sources','backups']:(R/n).mkdir(exist_ok=True)
D=Path.home()/'unixnu-work/UniXNU-gts9uwifi';P=Path('/mnt/c/Users/Zc4777/Documents/Codex/2026-11-11/f-tab-s9-ultra-wifi/work/audio-asp-v172')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for n in ['GtsBattery167.cpp','AudioProbe.cpp','GtsCs35l45.c','GtsCs35l45.h','GtsGoodixHid.cpp','AdspProbe.cpp','ShengAudioReach.c']:
    assert sha(D/'package'/n)==sha(P/'sources'/n),n
h=(C/'work/GtsCharge173.h').read_text();a=h.index('        // Upstream sm5714_muic_set_otg_path(false)');z=h.index('        vbus=0;pump=0;',a)
h=h[:a]+h[z:];h=h.replace('    unsigned usbRestores=0;\n','').replace('GtsCharge173','GtsCharge174').replace('GTS_CHARGE173_H','GTS_CHARGE174_H')
assert '0x25,5' not in h and '0x25,6' not in h
(D/'package/GtsCharge174.h').write_text(h)
s=(C/'work/audio-path-v173/sources/GtsBattery167.cpp').read_text()
a=s.index('            if(charger.polls%12==1 || result!=charger.lastResult) {');z=s.index('            charger.lastResult=result;',a);s=s[:a]+s[z:]
s=s.replace('GtsCharge173','GtsCharge174').replace('GTSCHG173','GTSCHG174')
s=s.replace('    GtsCharge174 charger;', '    GtsCharge174 charger;\n    uint64_t chargeAfter=0;')
s=s.replace('        if(got) {','        if(got && mach_absolute_time()>=chargeAfter) {')
s=s.replace('        timer->setTimeoutMS(1000);','''        uint64_t delay=0;nanoseconds_to_absolutetime(60000000000ULL,&delay);
        chargeAfter=mach_absolute_time()+delay;
        kprintf("GTSCHG174 deferred-seconds=60 switching-only=1\\n");
        timer->setTimeoutMS(1000);''',1)
s=s.replace('id!=0xff && id!=0 &&','(id&15)==1 &&')
assert 'GTSUSB173' not in s
shutil.copyfile(D/'package/GtsBattery167.cpp',R/'backups/GtsBattery167.cpp')
(D/'package/GtsBattery167.cpp').write_text(s)
for n in ['GtsBattery167.cpp','GtsCharge174.h']:shutil.copyfile(D/'package'/n,R/'sources'/n)
for n in ['payload.img','checks.json']:shutil.copyfile(P/'metadata'/n,R/'metadata'/n)
usb=D.parent/'UniXNU/out/feeds/QcomXnuUsbDebug-f3fe1fcc'
assert sha(usb/'kernel/QcomXnuUsbDebug.c')=='ef56ad88ebac5cda42aeacfb3e48bc67ae55fee049bcf1303097460b8fe8ce19'
(R/'baseline-scope.json').write_text(json.dumps(dict(USB_source_sha256=sha(usb/'kernel/QcomXnuUsbDebug.c'),USB_inventory={str(p.relative_to(usb)):sha(p) for p in usb.rglob('*') if p.is_file() and p.suffix in ['.h','.c']},unchanged={n:sha(D/'package'/n) for n in ['AudioProbe.cpp','GtsCs35l45.c','GtsCs35l45.h','GtsGoodixHid.cpp','AdspProbe.cpp','ShengAudioReach.c']},changed=['GtsBattery167.cpp','GtsCharge174.h']),indent=2))
print('PASS174 charging-only source staged, all audio and USB sources match172, no MUIC or USB routing writes')
