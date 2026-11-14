from pathlib import Path
M=Path('/home/zc4777/unixnu-work/UniXNU/out/feeds/QcomXnuUsbDebug-f3fe1fcc')
for name,ranges in {
 'kernel/QcomXnuUsbDebug.c':[(848,920),(990,1030),(1150,1210)],
 'usb/Dwc3.c':[(395,430),(560,626)],
 'patches/darwin23/0002-qcom-usb-debug-worker.patch':[(1,190)],
}.items():
    p=M/name;lines=p.read_text().splitlines();print('\nFILE',name)
    for a,z in ranges:
        for i in range(a-1,min(z,len(lines))):print(f'{i+1}: {lines[i]}')
lines=(M/'kernel/QcomXnuUsbDebug.c').read_text().splitlines()
for i,line in enumerate(lines):
    if any(x in line for x in ['static int poll_owned','usb_recoveries <','usb_recoveries++','qcom_usb_debug_poll(void)']):
        print('\nPOLL',i+1)
        for j in range(max(0,i-2),min(i+31,len(lines))):print(f'{j+1}: {lines[j]}')
