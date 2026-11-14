from pathlib import Path
import shutil

workspace = Path(__file__).resolve().parents[1]
previous = workspace / 'work/wifi187'
out = workspace / 'work/wifi188'
root = Path.home() / 'unixnu-work'
package = root / 'UniXNU-gts9uwifi/package'
driver = root / 'Ath12kWifi'
for name in ('kernel', 'metadata', 'sources'):
    (out / name).mkdir(parents=True, exist_ok=True)
for name in ('payload.img', 'checks.json', 'unixnu.toml'):
    shutil.copyfile(previous / 'metadata' / name, out / 'metadata' / name)
shutil.copyfile(previous / 'firmware.json', out / 'firmware.json')


def baseline(path):
    saved = out / 'sources' / (path.stem + '.baseline' + path.suffix)
    if not saved.exists():
        shutil.copyfile(path, saved)
    return saved.read_text()


def replace(source, old, new):
    assert source.count(old) == 1, old
    return source.replace(old, new)


header_path = driver / 'include/nw_abi.h'
header = baseline(header_path)
header = replace(header, 'int nw_wifi_bss_count(void);', '''/* Worker-only initial scan before a native control client takes ownership.
 * Uses the same cfg80211 scan operation and completion/BSS observers. */
int nw_wifi_scan_kernel(const uint8_t *ssid, size_t len);
int nw_wifi_bss_count(void);''')

cfg_path = driver / 'src/nw_cfg80211_control.c'
cfg = baseline(cfg_path)
point = 'static int snapshot_build(struct cfg80211_registered_device *rdev) {'
cfg = replace(cfg, point, '''int nw_wifi_scan_kernel(const uint8_t *ssid, size_t length) {
  if (length > IEEE80211_MAX_SSID_LEN || (length && !ssid)) return -EINVAL;
  /* Socket callbacks only enqueue. Ownership changes on this same worker. */
  if (owner) return -EBUSY;
  if (!primary || !radio_enabled || !netif_running(primary)) return -ENETDOWN;
  uint8_t bytes[128], scan_ssid[33] = {0};
  scan_ssid[0] = length;
  if (length) memcpy(scan_ssid + 1, ssid, length);
  struct nw_control_builder builder;
  struct nw_control_view view;
  if (nw_control_begin(&builder, bytes, sizeof(bytes), NW_CONTROL_REQUEST,
                       NW_CONTROL_SCAN, 0, 0, generation, 0) ||
      nw_control_put(&builder, NW_CONTROL_ATTR_SCAN_SSIDS, scan_ssid, sizeof(scan_ssid)) ||
      nw_control_decode(bytes, builder.length, &view)) return -EINVAL;
  struct cfg80211_registered_device *rdev = wiphy_to_rdev(primary->ieee80211_ptr->wiphy);
  rtnl_lock();
  wiphy_lock(&rdev->wiphy);
  const int result = scan(rdev, &view);
  wiphy_unlock(&rdev->wiphy);
  rtnl_unlock();
  lx_log(6, "wifi: initial cfg80211 scan result %d", result);
  return result;
}
''' + point)

runtime_path = package / 'GtsWifiRuntime178.cpp'
runtime = baseline(runtime_path)
runtime = replace(runtime, 'int scan=nw_wifi_scan(nullptr,0);', 'int scan=nw_wifi_scan_kernel(nullptr,0);')
runtime = replace(runtime, 'GTSWIFI178 scan-request=%d', 'GTSWIFI188 hardware-scan-request=%d')
runtime = replace(runtime, 'if(!scan)scanned=true;', 'scanned=true;')
runtime = replace(runtime, 'GTSWIFI178 scan-done=%u bss=%d\\n",scansDone,n',
                  'GTSWIFI188 hardware-scan-done=%u completed=%u bss=%d\\n",scansDone,nw_wifi_stats.scans,n')

builder_path = root / 'UniXNU-gts9uwifi/scripts/build-ath12k-wifi.py'
builder = baseline(builder_path)
builder = replace(builder, "'_nw_wifi_scan',", "'_nw_wifi_scan', '_nw_wifi_scan_kernel',")

for path, source in ((header_path, header), (cfg_path, cfg), (runtime_path, runtime), (builder_path, builder)):
    path.write_text(source)
    (out / 'sources' / path.name).write_text(source)
