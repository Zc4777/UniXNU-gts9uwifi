from pathlib import Path
import difflib
import shutil

workspace = Path(__file__).resolve().parents[1]
previous = workspace / 'work/wifi192'
out = workspace / 'work/wifi193'
root = Path.home() / 'unixnu-work'
board = root / 'UniXNU-gts9uwifi'
for name in ('kernel', 'metadata', 'sources', 'userspace'):
    (out / name).mkdir(parents=True, exist_ok=True)
for name in ('payload.img', 'unixnu.toml'):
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


launcher_path = board / 'package/GtsGpuBootLauncher120.cpp'
launcher = baseline(launcher_path)
launcher = launcher.replace('wifiSupervisor191', 'wifiSupervisor193').replace('wifi-supervisor191', 'wifi-supervisor193')
launcher = launcher.replace('wifi-spawn191', 'wifi-spawn193').replace('wifi-exit191', 'wifi-exit193')
launcher = replace(launcher, 'char *wifiArguments[]={const_cast<char *>("/usr/libexec/gtsgpulaunch117"),',
                   'char *wifiArguments[]={const_cast<char *>("/usr/libexec/gtswifilaunch193"),')
# The signed service retains category 5 (init parent). Its supervisor is a
# separately signed ordinary helper, category 7, like the existing GPU probe.
launcher = replace(launcher, 'const_cast<char *>("-q"),const_cast<char *>("-s"),nullptr};',
                   'const_cast<char *>("-q"),nullptr};')
launcher_path.write_text(launcher)
(out / 'sources' / launcher_path.name).write_text(launcher)

net_path = board / 'package/GtsWifiNet189.cpp'
net = baseline(net_path)
net = replace(net, 'struct channel {', '''// Exact 21H461 IO80211 __dispatchAsyncAssocEvent reads three 44-byte
// attempt records (BSSID at +16), and the extended status at +0x94.
// Its authoritative association result is queried separately with ioctl 21.
struct assoc_event17 {
  uint8_t attempts[3][44]; uint32_t reserved[4], extended_status;
};
static_assert(sizeof(assoc_event17) == 0x98 && __builtin_offsetof(assoc_event17, extended_status) == 0x94,
              "21H461 association completion event");
struct channel {''')
net = replace(net, '// 24A446 IO80211 __performAssociation uses', '''// 21H461 __performAssociation writes 856 bytes. The target's stores prove
// SSID length at +0x0c, BSSID +0x30, key version/length/cipher +0x38/3c/40,
// credential bytes +0x48, with the original 16-bit authentication fields.
struct assoc_request17 {
  uint32_t version; uint16_t mode, auth_lower, auth_upper, unused;
  assoc_parameters network; uint8_t rest[0x358 - 0x88];
};
static_assert(sizeof(assoc_request17) == 856 && __builtin_offsetof(assoc_request17, network) == 0x0c,
              "21H461 association request layout");
// 24A446 IO80211 __performAssociation uses''')
net = replace(net, 'bool gAssocModern;', 'bool gAssocModern;\nbool gAssoc17;\nuint64_t gScanStarted193;')
net = replace(net, '''  if (gAssocModern) {
    assoc_event27 event{};''', '''  if (gAssoc17) {
    assoc_event17 event{};
    nw_wifi_status current; nw_wifi_status_get(&current);
    memcpy(event.attempts[0] + 16, current.bssid, 6);
    post_event(kEvAssocDone, &event, sizeof event);
  } else if (gAssocModern) {
    assoc_event27 event{};''')
net = replace(net, '''void on_scan_done() { __atomic_store_n(&gScanning, 0u, __ATOMIC_RELEASE); gScanCursor = 0; post_event(kEvScanDone, nullptr, 0); }''', '''void on_scan_done() {
  const uint64_t started = __atomic_exchange_n(&gScanStarted193, 0ULL, __ATOMIC_ACQ_REL);
  uint64_t elapsed = 0;
  if (started) absolutetime_to_nanoseconds(mach_absolute_time() - started, &elapsed);
  log(6, "wifi-net: scan complete ms=%llu hardware-scans=%u bss=%d", elapsed / 1000000,
      nw_wifi_stats.scans, nw_wifi_bss_count());
  __atomic_store_n(&gScanning, 0u, __ATOMIC_RELEASE); gScanCursor = 0; post_event(kEvScanDone, nullptr, 0);
}''')
net = replace(net, 'rq.req_len != sizeof(assoc_request) && rq.req_len != sizeof(assoc_request27)',
                   'rq.req_len != sizeof(assoc_request) && rq.req_len != sizeof(assoc_request27) && rq.req_len != sizeof(assoc_request17)')
net = replace(net, 'union { assoc_request legacy; assoc_request27 current; } wire;',
                   'union { assoc_request legacy; assoc_request27 current; assoc_request17 target; } wire;')
net = replace(net, '''    if (rq.req_len == sizeof(assoc_request27)) {''', '''    if (rq.req_len == sizeof(assoc_request17)) {
      if (wire.target.version != 1) error = EINVAL;
      else { out = wire.target.network; log(6, "wifi-net: join17 auth lower %x upper %x", wire.target.auth_lower, wire.target.auth_upper); }
    } else if (rq.req_len == sizeof(assoc_request27)) {''')
net = replace(net, '''      // joining or joined: a scan takes''', '''      nw_control_stats control193{}; nw_wifi_control_stats_get(&control193);
      if (!control193.active_session) {
        if (!nw_wifi_bss_count()) return EAGAIN;
        if (!gCachedScan) gCachedScan = thread_call_allocate(cached_scan_done, nullptr);
        if (!gCachedScan) return ENOMEM;
        log(6, "wifi-net: controller starting: return held scan without 12s timeout");
        gScanning = 1; gScanCursor = 0; gResultsShown = 24;
        __atomic_store_n(&gScanStarted193, mach_absolute_time(), __ATOMIC_RELEASE);
        uint64_t at; clock_interval_to_deadline(100, kMillisecondScale, &at); thread_call_enter_delayed(gCachedScan, at);
        return 0;
      }
      // joining or joined: a scan takes''')
net = replace(net, '''      gScanning = 1; gScanCursor = 0; gResultsShown = 0;
      int result = nw_wifi_scan''', '''      gScanning = 1; gScanCursor = 0; gResultsShown = 0;
      __atomic_store_n(&gScanStarted193, mach_absolute_time(), __ATOMIC_RELEASE);
      int result = nw_wifi_scan''')
net = replace(net, 'gAssocResult = kAssocPending; gAssocModern = rq.req_len == sizeof(assoc_request27);',
    '''nw_control_stats owner193{}; nw_wifi_control_stats_get(&owner193);
      if (!owner193.active_session) { memset(pass, 0, sizeof pass); return EAGAIN; }
      gAssocResult = kAssocPending; gAssocModern = rq.req_len == sizeof(assoc_request27);
      gAssoc17 = rq.req_len == sizeof(assoc_request17);''')
net = replace(net, 'if (diagnostics && second % 10 == 0)', 'if ((diagnostics || second <= 120) && second % 10 == 0)')
net_path.write_text(net)
(out / 'sources' / net_path.name).write_text(net)

runtime_path = board / 'package/GtsWifiRuntime178.cpp'
runtime = baseline(runtime_path)
runtime = replace(runtime, 'if (status) {IOFree(owner, sizeof(*owner)); return controlError(status);}',
    'if (status) {kprintf("GTSWIFI193 control-attach failed=%d\\n", status); IOFree(owner, sizeof(*owner)); return controlError(status);}')
runtime = replace(runtime, '*information = owner; return 0;',
    '*information = owner; kprintf("GTSWIFI193 control-attach session=%llu unit=%u\\n", owner->session, owner->unit); return 0;')
runtime = replace(runtime, 'nw_wifi_control_detach(owner->session);',
    'kprintf("GTSWIFI193 control-detach session=%llu\\n", owner->session);\n    nw_wifi_control_detach(owner->session);')
runtime_path.write_text(runtime)
(out / 'sources' / runtime_path.name).write_text(runtime)

header_path = board / 'package/GtsUserdataGpu169.h'
header = baseline(header_path)
header = replace(header, 'gtsLoad32_169(boot+8)!=16)', 'gtsLoad32_169(boot+8)!=16 && gtsLoad32_169(boot+8)!=17)')
header_path.write_text(header)
(out / 'sources' / header_path.name).write_text(header)

xnu = root / 'UniXNU/out/gts9uwifi/ipados-17.7.11-21H461/gts9uwifi/tree/.cache/xnu-work/bsd/kern/kern_exec.c'
original = baseline(xnu)
updated = replace(original, 'native_gpu_addon_files != 18)', 'native_gpu_addon_files != 18 && native_gpu_addon_files != 19)')
updated = replace(updated, 'native_gpu_addon_files == 18)', 'native_gpu_addon_files == 18 || native_gpu_addon_files == 19)')
patch_name = 'zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz-wifi193-association.patch'
(board / 'patches/xnu' / patch_name).write_text(''.join(difflib.unified_diff(
    original.splitlines(True), updated.splitlines(True), fromfile='a/bsd/kern/kern_exec.c', tofile='b/bsd/kern/kern_exec.c')))
series = board / 'patches/xnu/series'
entries = series.read_text()
if patch_name not in entries:
    series.write_text(entries.rstrip() + '\n' + patch_name + '\n')
(out / 'sources/kern_exec.c').write_text(updated)
print('Staged193 exact21H461 association request/event, distinct helper roles, cached startup scans', flush=True)
