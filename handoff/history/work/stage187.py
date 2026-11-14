from pathlib import Path
import shutil

workspace = Path(__file__).resolve().parents[1]
previous = workspace / 'work/wifi186'
out = workspace / 'work/wifi187'
root = Path.home() / 'unixnu-work'
package = root / 'UniXNU-gts9uwifi/package'
for name in ('kernel', 'metadata', 'sources'):
    (out / name).mkdir(parents=True, exist_ok=True)
for name in ('payload.img', 'checks.json', 'unixnu.toml'):
    shutil.copyfile(previous / 'metadata' / name, out / 'metadata' / name)
shutil.copyfile(previous / 'firmware.json', out / 'firmware.json')


def replace(source, old, new):
    assert source.count(old) == 1, old
    return source.replace(old, new)


runtime_path = package / 'GtsWifiRuntime178.cpp'
baseline = out / 'sources/GtsWifiRuntime178.baseline.cpp'
if not baseline.exists():
    shutil.copyfile(runtime_path, baseline)
runtime = baseline.read_text()
runtime = replace(runtime, '#include "nw_abi.h"', '''#include "nw_abi.h"
#include "nw_control_endpoint.h"
#include <sys/kern_control.h>
#include <sys/kpi_mbuf.h>
#include <sys/errno.h>''')
reference = (workspace / 'work/wifi176/refs/sheng/package/WifiProbe.cpp').read_text()
start = reference.index('struct ControlClient {')
end = reference.index('\nvoid wifiStack(', start)
control = reference[start:end]
control = replace(control, 'void controlWake(void *) {sheng_wifi_wake();}', '''void controlWake(void *) {
    __atomic_store_n(&msiWake, 1u, __ATOMIC_RELEASE);
    thread_wakeup(event_t(&msiWake));
}''')
runtime = replace(runtime, 'char macText[32];size_t macBytes;',
                  '// XNU control socket adapter from the pinned SM8550 upstream board.\n'
                  + control + '\nchar macText[32];size_t macBytes;')
runtime = replace(runtime, ''' kprintf("GTSWIFI178 module-start firmware=official-HMT1.1 DMA=private-native4k scan=enabled\\n");r=nw_wifi_start''', ''' nw_wifi_set_platform(&platform);
 const int control = controlStart();
 kprintf("GTSWIFI187 control-endpoint=%d\\n", control);
 if (control) park("control-endpoint");
 kprintf("GTSWIFI178 module-start firmware=official-HMT1.1 DMA=private-native4k scan=enabled\\n");r=nw_wifi_start''')
runtime_path.write_text(runtime)
(out / 'sources' / runtime_path.name).write_text(runtime)

cfg_path = root / 'Ath12kWifi/src/nw_cfg80211_control.c'
baseline = out / 'sources/nw_cfg80211_control.baseline.c'
if not baseline.exists():
    shutil.copyfile(cfg_path, baseline)
cfg = baseline.read_text()
cfg = replace(cfg, '  return result == NW_CONTROL_OK ? 0 : -EBUSY;', '''  if (result != NW_CONTROL_OK) lx_log(3, "cfg80211: control bind status %d", result);
  if (result == NW_CONTROL_NOT_READY) return -ENODEV;
  return result == NW_CONTROL_OK ? 0 : -EBUSY;''')
cfg_path.write_text(cfg)
(out / 'sources' / cfg_path.name).write_text(cfg)
