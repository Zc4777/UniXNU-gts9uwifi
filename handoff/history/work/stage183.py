from pathlib import Path
import shutil
import subprocess

workspace = Path(__file__).resolve().parents[1]
previous = workspace / 'work/wifi182'
out = workspace / 'work/wifi183'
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
probe = replace(probe, 'extern "C" int gts_wifi_prepare182(void);',
                'extern "C" int gts_wifi_prepare182(void);\n'
                '#include "GtsWifiFirmware178.h"')
probe = replace(probe, 'volatile uint32_t *parf) {\n inspectDma177();',
                'volatile uint32_t *parf, bool startRuntime) {\n'
                ' kprintf("GTSWIFI183 phase=inspect-endpoint\\n");\n inspectDma177();')
probe = replace(probe, ' uint32_t saved=c[4];',
                ' kprintf("GTSWIFI183 phase=bar-sizing\\n");\n uint32_t saved=c[4];')
probe = replace(probe, ' auto m=w.va;uint32_t bhi=',
                ' kprintf("GTSWIFI183 phase=mhi-registers\\n");\n auto m=w.va;uint32_t bhi=')
probe = replace(probe, ''' kprintf("GTSWIFI182 phase=runtime-handoff\\n");
 gts_wifi_run178(c,d,parf,m,bar.size); // retains every MMIO mapping and DMA lease for this boot''', ''' if (startRuntime) {
  kprintf("GTSWIFI182 phase=runtime-handoff\\n");
  gts_wifi_run178(c,d,parf,m,bar.size); // retains every MMIO mapping and DMA lease for this boot
 } else {
  kprintf("GTSWIFI183 pcie-only-done endpoint=110717cb dma=0 firmware=0\\n");
 }''')
probe = replace(probe, 'void bringUp(Window &gcc, Window &tlmm)',
                'void bringUp(Window &gcc, Window &tlmm, bool startRuntime)')
probe = replace(probe, 'inspectEndpoint177(a,config.va,d,f);',
                'inspectEndpoint177(a,config.va,d,f,startRuntime);')
probe = replace(probe, '''void wifiThread(void *,wait_result_t) {
    thread_set_thread_name(current_thread(),"gts-wifi");
    unsigned delay = 75;''', '''enum WifiMode : unsigned { WifiFull = 1, WifiFirmwareOnly, WifiPcieOnly };

void wifiThread(void *context, wait_result_t) {
    const auto mode = static_cast<WifiMode>(reinterpret_cast<uintptr_t>(context));
    thread_set_thread_name(current_thread(),"gts-wifi");
    const unsigned defaultDelay = mode == WifiFirmwareOnly ? 35 : 75;
    unsigned delay = defaultDelay;''')
probe = replace(probe, '''    if (delay < 20 || delay > 300) delay = 75;
    kprintf("GTSWIFI180 scheduled delay-seconds=%u\\n", delay);
    IOSleep(delay * 1000);
    const int prepared = gts_wifi_prepare182();
    if (prepared) {
        kprintf("GTSWIFI182 stopped=software-preparation status=%d\\n", prepared);
        thread_terminate(current_thread());
        return;
    }''', '''    if (delay < 20 || delay > 300) delay = defaultDelay;
    kprintf("GTSWIFI183 scheduled mode=%u delay-seconds=%u\\n", mode, delay);
    IOSleep(delay * 1000);
    kprintf("GTSWIFI183 worker-awake mode=%u\\n", mode);
    if (mode == WifiFirmwareOnly) {
        const int result = gts_wifi_firmware_prepare178();
        kprintf("GTSWIFI183 firmware-only-done status=%d\\n", result);
        thread_terminate(current_thread());
        return;
    }
    if (mode == WifiFull) {
        const int prepared = gts_wifi_prepare182();
        if (prepared) {
            kprintf("GTSWIFI182 stopped=software-preparation status=%d\\n", prepared);
            thread_terminate(current_thread());
            return;
        }
    }''')
probe = replace(probe, 'bringUp(gcc,tlmm);', 'bringUp(gcc,tlmm,mode == WifiFull);')
probe = replace(probe, '''    if(!enabled || !__sync_bool_compare_and_swap(&started,0u,1u))return;
    thread_t t=THREAD_NULL;int rc=kernel_thread_start(wifiThread,nullptr,&t);''', '''    if (enabled < WifiFull || enabled > WifiPcieOnly ||
        !__sync_bool_compare_and_swap(&started, 0u, 1u)) return;
    thread_t t = THREAD_NULL;
    int rc = kernel_thread_start(wifiThread, reinterpret_cast<void *>(uintptr_t(enabled)), &t);''')

firmware = (workspace / 'work/wifi179/sources/GtsWifiFirmware178.cpp').read_text()
firmware = replace(firmware, '  owned[i]=static_cast',
                   '  kprintf("GTSWIFI183 phase=firmware-alloc file=%s bytes=%llu\\n", f.name, (uint64_t)f.bytes);\n'
                   '  owned[i]=static_cast')
firmware = replace(firmware, '  int result = uncompress',
                   '  kprintf("GTSWIFI183 phase=firmware-inflate file=%s\\n", f.name);\n'
                   '  int result = uncompress')
firmware = replace(firmware, '  uint8_t digest[32];',
                   '  kprintf("GTSWIFI183 phase=firmware-hash file=%s\\n", f.name);\n'
                   '  uint8_t digest[32];')
for name, source in [('WifiProbe.cpp', probe), ('GtsWifiFirmware178.cpp', firmware)]:
    (package / name).write_text(source)
    (out / 'sources' / name).write_text(source)
shutil.copyfile(previous / 'sources/GtsWifiRuntime178.cpp', out / 'sources/GtsWifiRuntime178.cpp')

config = (previous / 'firmware-final/payload-verified/EFI/UniXNU/unixnu.toml').read_text()
entries = config.split('[[entry]]')
assert len(entries) == 5


def test_entry(entry_id, title, mode):
    test = replace(entries[2], 'id = "xnu-wifi"', f'id = "{entry_id}"')
    test = replace(test, 'title = "Boot (Wi-Fi test)"', f'title = "{title}"')
    return replace(test, 'gts-wifi=1 ', f'gts-wifi={mode} ')


firmware_test = test_entry('xnu-wifi-firmware', 'Boot (Wi-Fi firmware only)', 2)
pcie_test = test_entry('xnu-wifi-pcie', 'Boot (Wi-Fi PCIe only)', 3)
config = '[[entry]]'.join([*entries[:2], firmware_test, pcie_test, *entries[3:]])
path = out / 'metadata/unixnu.toml'
path.write_text(config)
subprocess.run(['mcopy', '-o', '-i', str(out / 'metadata/payload.img'),
                str(path), '::/EFI/UniXNU/unixnu.toml'], check=True)
