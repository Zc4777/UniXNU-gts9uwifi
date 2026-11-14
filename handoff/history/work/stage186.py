from pathlib import Path
import shutil

workspace = Path(__file__).resolve().parents[1]
previous = workspace / 'work/wifi185'
out = workspace / 'work/wifi186'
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


probe = (workspace / 'work/wifi184/sources/WifiProbe.cpp').read_text()
probe = replace(probe, 'extern "C" int gts_wifi_power176(void);',
                'extern "C" int gts_wifi_power176(void);\n'
                'extern "C" bool gts_audio_bootstrap_finished186(void);')
start = probe.index('    constexpr unsigned defaultDelay = 75;')
end = probe.index('    Window gcc=', start)
probe = probe[:start] + '''    kprintf("GTSWIFI186 waiting=board-bootstrap mode=%u\\n", mode);
    for (unsigned poll = 0; poll < 600 && !gts_audio_bootstrap_finished186(); ++poll) {
        IOSleep(100);
    }
    if (!gts_audio_bootstrap_finished186()) {
        kprintf("GTSWIFI186 stopped=board-bootstrap-timeout\\n");
        thread_terminate(current_thread());
        return;
    }
    kprintf("GTSWIFI186 board-ready mode=%u\\n", mode);
''' + probe[end:]

audio_path = package / 'GtsAudioStart170.cpp'
baseline = out / 'sources/GtsAudioStart170.baseline.cpp'
if not baseline.exists():
    shutil.copyfile(audio_path, baseline)
audio = baseline.read_text()
audio = replace(audio, 'static IOLock *gtsAppsSmmuLock170;', '''static IOLock *gtsAppsSmmuLock170;
static bool gtsAudioBootstrapFinished186;
extern "C" bool gts_audio_bootstrap_finished186(void) {
    return __atomic_load_n(&gtsAudioBootstrapFinished186, __ATOMIC_ACQUIRE);
}''')
audio = replace(audio, '''    unsigned dsp=2;PE_parse_boot_argn("adsp",&dsp,sizeof(dsp));if(!dsp)return;
    gtsAppsSmmuLock170=IOLockAlloc();if(!gtsAppsSmmuLock170)return;
    sheng_adsp_probe();sheng_audio_probe();''', '''    unsigned dsp=2;PE_parse_boot_argn("adsp",&dsp,sizeof(dsp));
    gtsAppsSmmuLock170=IOLockAlloc();if(!gtsAppsSmmuLock170)return;
    if (dsp) { sheng_adsp_probe(); sheng_audio_probe(); }
    __atomic_store_n(&gtsAudioBootstrapFinished186, true, __ATOMIC_RELEASE);
    if (!dsp) return;''')

driver_path = root / 'Ath12kWifi/src/nw_wifi.c'
baseline = out / 'sources/nw_wifi.baseline.c'
if not baseline.exists():
    shutil.copyfile(driver_path, baseline)
driver = baseline.read_text()
for label, call in [('runtime', 'nw_mainline_init()'), ('cfg80211', 'lx_init_cfg80211_init()'),
                    ('mac80211', 'lx_init_ieee80211_init()'), ('mhi-bus', 'mhi_init_hook()'),
                    ('qrtr-mhi', 'nw_qrtr_mhi_register()'), ('ath12k-pci', 'ath12k_wifi7_pci_init()')]:
    prefix = 'int r' if label == 'runtime' else 'r'
    old = f'  {prefix} = {call};'
    driver = replace(driver, old, f'  step = "{label}";\n{old}')
driver = replace(driver, '  step = "runtime";', '  const char *step = "runtime";')
driver = replace(driver, '  nw_wifi_stats.last_err = r; nw_wifi_stop(); lx_log(3, "wifi: driver start failed: %d", r); return r;',
                 '  lx_log(3, "wifi: init %s failed: %d", step, r);\n'
                 '  nw_wifi_stats.last_err = r; nw_wifi_stop(); return r;')

for path, source in ((package / 'WifiProbe.cpp', probe), (audio_path, audio), (driver_path, driver)):
    path.write_text(source)
    (out / 'sources' / path.name).write_text(source)
