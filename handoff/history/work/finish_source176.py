from pathlib import Path
import shutil
C=Path(__file__).resolve().parents[1];R=C/'work/wifi176';P=Path.home()/'unixnu-work/UniXNU-gts9uwifi/package'
p=P/'AdspProbe.cpp';s=p.read_text().replace('    IOFreeData(db,kCmdDbSize);\n    for(unsigned i=0;valid', '''    QcomRpmhResource bcm={};
    bool haveBcm=qcom_cmd_db_find(db,kCmdDbSize,"SN7",&bcm)==0 && ((bcm.address>>16)&7)==5 && bcm.level_count>=3 && (bcm.levels[0] || bcm.levels[1]) && bcm.levels[2];
    IOFreeData(db,kCmdDbSize);
    if(!haveBcm)return -8;
    for(unsigned i=0;valid''')
s=s.replace('    for(const char *msg:gtsWlanPdc176)', '''    const uint64_t unit=bcm.levels[0]|uint64_t(bcm.levels[1])<<16;
    uint64_t bw=(((2000000ull*bcm.levels[2]+15)/16)*1000+unit-1)/unit;
    uint32_t vote=bw<1?1:bw>0x3fff?0x3fff:(uint32_t)bw;
    uint32_t bcmValue=1u<<30|1u<<29|vote<<14|vote;
    for(const char *msg:gtsWlanPdc176)''')
s=s.replace('    return 0;\n}\n\nvoid adspThread(', '''    if(!wlanWrite176(bcm.address,bcmValue))return -9;
    kprintf("GTSWIFI176 noc=SN7 addr=%x vote=%x\\n",bcm.address,bcmValue);
    return 0;
}

void adspThread(''')
assert 'noc=SN7' in s;p.write_text(s)
p=P/'WifiProbe.cpp';s=p.read_text().replace('    pmicSleepClk(p, apid, native_wifi_pmic + 7);\n}', '''    pmicSleepClk(p, apid, native_wifi_pmic + 7);
    if((native_wifi_pmic[7]>>16&3)!=1 || (native_wifi_pmic[8]>>16&15)!=2 || !(native_wifi_pmic[9]&0x80))native_wifi_pmic[10]=0x20;
}''');p.write_text(s)
for n in ['AdspProbe.cpp','WifiProbe.cpp']:shutil.copyfile(P/n,R/'sources'/n)
print('FINAL176 source: checked sleep clock and SN7 bandwidth vote',flush=True)
