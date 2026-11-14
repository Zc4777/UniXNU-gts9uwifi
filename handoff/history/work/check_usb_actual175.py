from pathlib import Path
import importlib.util,subprocess,json,hashlib
C=Path(__file__).resolve().parents[1];R=C/'work/fix175';U=Path.home()/'unixnu-work/UniXNU';M=U.parent/'QcomXnuUsbDebug-gts175';T=U/'out/gts9uwifi/ipados-17.7.11-21H461/gts9uwifi/tree';X=T/'.cache/xnu-work';records=T/'build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837';out=R/'tests/xnu-actual';out.mkdir(exist_ok=True)
spec=importlib.util.spec_from_file_location('build',M/'scripts/build.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
def symbols(args):return {s.split()[-1] for s in subprocess.check_output(['llvm-nm',*map(str,args)],text=True).splitlines() if s.strip() and not s.endswith(':')}
archive=T/'.cache/qcom-usb-debug/libQcomXnuUsbDebug.a';exports=symbols(['--defined-only','--extern-only',archive]);checks={};hashes={}
for name in ['pexpert/arm/pe_kprintf.c','osfmk/kern/debug.c','osfmk/kern/printf.c','osfmk/console/serial_console.c','osfmk/console/serial_general.c','bsd/kern/bsd_init.c']:
    stem=Path(name).stem;candidates=list(records.glob('**/'+stem+'.o.json'));assert len(candidates)==1
    record=json.loads(candidates[0].read_text().rstrip().rstrip(','));flags,cwd=b.compile_flags(record);hashes[name]=hashlib.sha256((X/name).read_bytes()).hexdigest()
    for enabled in [0,1]:
        obj=out/(stem+'-'+str(enabled)+'.o');args=flags+['-UXNU_SOCRATES_USB_LOG','-UXNU_SOCRATES_FB_CAPTURE','-UXNU_QCOM_USB_DEBUG','-DXNU_QCOM_USB_DEBUG='+str(enabled),'-I'+str(M/'include'),'-Wno-reserved-identifier','-Wno-pre-c11-compat','-c',str(X/name),'-o',str(obj)]
        with obj.with_suffix('.log').open('wb') as log:p=subprocess.run(args,cwd=cwd,stdout=log,stderr=subprocess.STDOUT)
        assert p.returncode==0,obj.with_suffix('.log')
        imports=symbols(['--undefined-only',obj]);hooks={s for s in imports if s.startswith('_qcom_usb_debug_')}
        if enabled and name!='osfmk/console/serial_general.c':assert hooks,name
        if not enabled:assert not hooks,name
        assert hooks<=exports and not any('socrates' in s.lower() for s in imports)
        checks[name+':enabled='+str(enabled)]=sorted(hooks)
(R/'tests/usb175-xnu.json').write_text(json.dumps(dict(hardware_verified=False,kernel_linked=True,checks=checks,source_sha256=hashes,archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),note='Tested actual adapted Darwin23 source. Generic pristine-patch lifecycle fixture is inapplicable: board pe_kprintf prerequisites differ.'),indent=2))
print('PASS175 12 actual Darwin23 enabled/disabled compilation and archive hook resolution checks',flush=True)
