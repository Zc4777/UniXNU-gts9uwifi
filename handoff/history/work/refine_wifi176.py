from pathlib import Path
import shutil
C=Path(__file__).resolve().parents[1];R=C/'work/wifi176';P=Path.home()/'unixnu-work/UniXNU-gts9uwifi/package'
p=P/'AdspProbe.cpp';s=p.read_text()
s=s.replace('    IOFreeData(db,kCmdDbSize);\n    if(!valid)return -3;', '''    IOFreeData(db,kCmdDbSize);
    for(unsigned i=0;valid && i<7;++i)for(unsigned j=0;j<i;++j)if(rails[i].address==rails[j].address)valid=false;
    if(!valid)return -3;
    // The board table is a maximum as well as the selected target. Refuse a
    // conflicting retained HLOS request; never enable a rail at an unknown
    // inherited overvoltage, and never lower another owner's request.
    for(unsigned i=0;i<7;++i)for(unsigned t=0;t<7;++t)for(unsigned c=0;c<16;++c) {
        uint32_t b=kRscTcs+gLayout.tcs_stride*t+gLayout.cmd_stride*c;
        if((rd(gRsc,b+gLayout.cmd_msgid)&0x10000) && rd(gRsc,b+gLayout.cmd_addr)==rails[i].address && rd(gRsc,b+gLayout.cmd_data)>gtsWlanRails176[i].mv)return -7;
    }''')
a=s.index('        // Preserve a larger retained voltage request instead of lowering it.');z=s.index('        if(!wlanWrite176(',a)
s=s[:a]+'        uint32_t mv=gtsWlanRails176[i].mv;\n'+s[z:];p.write_text(s)
p=P/'WifiProbe.cpp';s=p.read_text().replace('setPin(t, kWlanEn, 1u | 3u << 6 | 1u << 9,','setPin(t, kWlanEn, 3u | 7u << 6 | 1u << 9,')
s=s.replace('    waitClear(&g[kAuxRcg / 4], 1u, 100);\n    waitClear(&g[kRchngRcg / 4], 1u, 100);','    if(!waitClear(&g[kAuxRcg / 4],1u,100) || !waitClear(&g[kRchngRcg / 4],1u,100)){native_wifi_stats[0]=-12;return;}')
p.write_text(s)
for n in ['AdspProbe.cpp','WifiProbe.cpp']:shutil.copyfile(P/n,R/'sources'/n)
print('REFINED176 retained-voltage conflicts refused before writes; Samsung WLAN pin settings and checked clocks',flush=True)
