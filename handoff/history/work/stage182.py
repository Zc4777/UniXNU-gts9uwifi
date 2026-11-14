from pathlib import Path
import shutil

workspace = Path(__file__).resolve().parents[1]
previous = workspace / 'work/wifi181'
out = workspace / 'work/wifi182'
package = Path.home() / 'unixnu-work/UniXNU-gts9uwifi/package'
for name in ('kernel', 'metadata', 'sources'):
    (out / name).mkdir(parents=True, exist_ok=True)
for name in ('payload.img', 'checks.json'):
    shutil.copyfile(previous / 'metadata' / name, out / 'metadata' / name)
shutil.copyfile(previous / 'firmware.json', out / 'firmware.json')

def replace(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)

probe = (previous / 'sources/WifiProbe.cpp').read_text()
probe = replace(probe, 'extern "C" void gts_wifi_run178', 'extern "C" int gts_wifi_prepare182(void);\nextern "C" void gts_wifi_run178')
probe = replace(probe, ' native_wifi_stats[0]=18;\n gts_wifi_run178', ' native_wifi_stats[0]=18;\n kprintf("GTSWIFI182 phase=runtime-handoff\\n");\n gts_wifi_run178')
probe = replace(probe, '    IOSleep(delay * 1000);\n    Window gcc', '''    IOSleep(delay * 1000);
    const int prepared = gts_wifi_prepare182();
    if (prepared) {
        kprintf("GTSWIFI182 stopped=software-preparation status=%d\\n", prepared);
        thread_terminate(current_thread());
        return;
    }
    Window gcc''')

runtime = (workspace / 'work/GtsWifiRuntime178.cpp').read_text()
runtime = replace(runtime, 'GtsWifiDma178 dma;', '''GtsWifiDma178 dma;
bool softwareReady, busMasterRequested;''')
runtime = replace(runtime, ''' uint32_t cap=cfg[0x34/4]&255;uint64_t visited=0;
 for(unsigned n=0;cap && n<48;++n){if(cap<0x40 || cap>0xfc || (cap&3) || (visited&(1ull<<(cap/4))))return false;visited|=1ull<<(cap/4);uint32_t v=cfg[cap/4];if((v&255)==0x10)pcieCap=cap;if((v&255)==5)msiCap=cap;cap=(v>>8)&255;}''', ''' auto linkReady = [] {
  return (dbi[0x72c / 4] & 0x10u) && (dbi[0x728 / 4] & 0x3fu) == 0x11u;
 };
 if (!linkReady()) return false;
 kprintf("GTSWIFI182 phase=read-cap-pointer\\n");
 uint32_t cap = cfg[0x34 / 4] & 255u;
 uint64_t visited = 0;
 for (unsigned n = 0; cap && n < 48; ++n) {
  if (cap < 0x40 || cap > 0xfc || (cap & 3) || (visited & (1ull << (cap / 4)))) return false;
  visited |= 1ull << (cap / 4);
  IOSleep(2);
  if (!linkReady()) return false;
  kprintf("GTSWIFI182 phase=read-cap offset=%x\\n", cap);
  const uint32_t value = cfg[cap / 4];
  if ((value & 255u) == 0x10u) pcieCap = cap;
  if ((value & 255u) == 5u) msiCap = cap;
  cap = (value >> 8) & 255u;
 }''')
runtime = replace(runtime, '''extern "C" void gts_wifi_quiesce178(void) {
 if(dbi){dbi[0x828/4]=0;dbi[0x82c/4]=0xffffffffu;dbi[1]=(dbi[1]&0xffffu)&~4u;}
 if(cfg && cfg[0]==0x110717cbu)cfg[1]=(cfg[1]&0xffffu)&~4u;''', '''extern "C" int gts_wifi_prepare182(void) {
 kprintf("GTSWIFI182 phase=prepare-mac\\n");
 if (!prepareMac()) return -1;
 kprintf("GTSWIFI182 phase=inflate-firmware\\n");
 const int result = gts_wifi_firmware_prepare178();
 if (result) return result;
 softwareReady = true;
 kprintf("GTSWIFI182 software-ready=1\\n");
 return 0;
}
extern "C" void gts_wifi_quiesce178(void) {
 if (!busMasterRequested) return;
 if (dbi) {
  dbi[0x828/4] = 0;
  dbi[0x82c/4] = 0xffffffffu;
  dbi[1] = (dbi[1] & 0xffffu) & ~4u;
  if (cfg && (dbi[0x72c/4] & 0x10u) && (dbi[0x728/4] & 0x3fu) == 0x11u)
   cfg[1] = (cfg[1] & 0xffffu) & ~4u;
 }''')
runtime = replace(runtime, ''' if(!cfg || !dbi || !parf || !bar || bytes!=0x200000 || cfg[0]!=0x110717cbu || (cfg[1]&4) || (dbi[1]&4))park("entry-precondition");
 if(!findCaps())park("capabilities");if(!prepareMac())park("missing-stable-chip-id");
 if(gts_wifi_firmware_prepare178())park("firmware-validation");''', ''' // The board already verified the endpoint identity and the memory-only PCI command.
 if (!softwareReady || !cfg || !dbi || !parf || !bar || bytes != 0x200000 ||
     (dbi[1] & 4u)) park("entry-precondition");
 kprintf("GTSWIFI182 phase=capabilities\\n");
 if (!findCaps()) park("capabilities");
 kprintf("GTSWIFI182 capabilities-ready pcie=%x msi=%x\\n", pcieCap, msiCap);''')
runtime = replace(runtime, ' dbi[1]=(dbi[1]&0xffffu)|6u;', ' busMasterRequested = true;\n dbi[1]=(dbi[1]&0xffffu)|6u;')
for name, contents in [('WifiProbe.cpp', probe), ('GtsWifiRuntime178.cpp', runtime)]:
    (package / name).write_text(contents)
    (out / 'sources' / name).write_text(contents)
