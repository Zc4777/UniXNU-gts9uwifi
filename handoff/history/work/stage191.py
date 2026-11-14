from pathlib import Path
import difflib
import shutil

workspace = Path(__file__).resolve().parents[1]
previous = workspace / 'work/wifi190'
out = workspace / 'work/wifi191'
root = Path.home() / 'unixnu-work'
board = root / 'UniXNU-gts9uwifi'
for name in ('kernel', 'metadata', 'sources', 'userspace'):
    (out / name).mkdir(parents=True, exist_ok=True)
for name in ('payload.img', 'checks.json', 'unixnu.toml'):
    shutil.copyfile(previous / 'metadata' / name, out / 'metadata' / name)
shutil.copyfile(previous / 'firmware.json', out / 'firmware.json')


def replace(source, old, new):
    assert source.count(old) == 1, old
    return source.replace(old, new)


path = board / 'package/GtsGpuBootLauncher120.cpp'
baseline = out / 'sources/GtsGpuBootLauncher120.baseline.cpp'
if not baseline.exists():
    shutil.copyfile(path, baseline)
launcher = baseline.read_text()
launcher = replace(launcher, '#include <sys/sysctl.h>', '#include <sys/sysctl.h>\n#include <sys/wait.h>')
launcher = replace(launcher, 'static void launch117() {', '''// iOS17 permits this signed owner executable and its ordinary child launch.
// Keep Wi-Fi authentication alive through the same observed startup carrier.
static int wifiSupervisor191() {
 for (;;) {
  char *arguments[]={const_cast<char *>("/usr/libexec/unixnu-wpa_supplicant"),
      const_cast<char *>("-Dsheng"),const_cast<char *>("-ien0"),
      const_cast<char *>("-c/private/var/ngpu/etc/wifi/wpa_supplicant.conf"),
      const_cast<char *>("-q"),const_cast<char *>("-s"),nullptr};
  char path[]="PATH=/usr/bin:/bin:/usr/sbin:/sbin"; char *environment[]={path,nullptr};
  pid_t child=0;
  int error=posix_spawn(&child,arguments[0],nullptr,nullptr,arguments,environment);
  log117("wifi-spawn191",error,error?0:child);
  if (!error) {
   int status=0;
   pid_t waited;
   do {waited=waitpid(child,&status,0);} while(waited<0 && errno==EINTR);
   log117("wifi-exit191",waited<0?errno:status,child);
  }
  sleep(3);
 }
}
static void launch117() {''')
launcher = replace(launcher, ''' posix_spawnattr_destroy(&attributes);posix_spawn_file_actions_destroy(&actions);close(marker);log117("probe-spawn",status,status?0:child);
}''', ''' log117("probe-spawn",status,status?0:child);
 char *wifiArguments[]={const_cast<char *>("/usr/libexec/gtsgpulaunch117"),
     const_cast<char *>("--wifi-supervisor191"),nullptr};
 pid_t wifi=0;
 const int wifiStatus=posix_spawn(&wifi,wifiArguments[0],&actions,&attributes,wifiArguments,env);
 log117("wifi-supervisor191",wifiStatus,wifiStatus?0:wifi);
 posix_spawnattr_destroy(&attributes);posix_spawn_file_actions_destroy(&actions);close(marker);
}''')
launcher = replace(launcher, 'int main() {', '''int main(int argc,char **argv) {
 if(argc==2 && !strcmp(argv[1],"--wifi-supervisor191"))return wifiSupervisor191();''')
path.write_text(launcher)
(out / 'sources' / path.name).write_text(launcher)

xnu = root / 'UniXNU/out/gts9uwifi/ipados-17.7.11-21H461/gts9uwifi/tree/.cache/xnu-work/bsd/kern/kern_exec.c'
baseline = out / 'sources/kern_exec.baseline.c'
if not baseline.exists():
    shutil.copyfile(xnu, baseline)
original = baseline.read_text()
updated = replace(original, '%s.unixnu-wifi190-backup', '%s.unixnu-wifi191-backup')
patch_name = 'zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz-wifi191-capability.patch'
(board / 'patches/xnu' / patch_name).write_text(''.join(difflib.unified_diff(
    original.splitlines(True), updated.splitlines(True), fromfile='a/bsd/kern/kern_exec.c', tofile='b/bsd/kern/kern_exec.c')))
series = board / 'patches/xnu/series'
entries = series.read_text()
if patch_name not in entries:
    series.write_text(entries.rstrip() + '\n' + patch_name + '\n')
