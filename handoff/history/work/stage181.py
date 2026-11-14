from pathlib import Path
import shutil, subprocess

workspace = Path(__file__).resolve().parents[1]
previous = workspace / 'work/wifi180'
out = workspace / 'work/wifi181'
for name in ('kernel', 'metadata', 'sources'):
    (out / name).mkdir(parents=True, exist_ok=True)
probe = Path.home() / 'unixnu-work/UniXNU-gts9uwifi/package/WifiProbe.cpp'
source = (previous / 'sources/WifiProbe.cpp').read_text()
old = '    d[kBusNumbers / 4] = 0x00010100;'
new = '''    // Qualify the root port's PCIe capability before changing link policy.
    constexpr unsigned pcieCap = 0x70;
    if ((d[pcieCap / 4] & 0xffu) != 0x10u) {
        kprintf("GTSWIFI181 refused=root-pcie-cap id=%x\\n", d[pcieCap / 4]);
        release(dbi); release(parf); native_wifi_stats[0] = -20; return;
    }
    auto control16 = [&](unsigned offset, unsigned clear, unsigned set) {
        auto reg = reinterpret_cast<volatile uint16_t *>(d) + offset / 2;
        *reg = (*reg & ~clear) | set;
    };
    control16(pcieCap + 0x10, 3u, 0);       // ASPM off during enumeration.
    control16(pcieCap + 0x28, 0x1fu, 0);    // Enable default completion timeout.
    control16(pcieCap + 0x30, 0xfu, 1u);     // Target Gen1 before LTSSM starts.
    const unsigned targetSpeed = d[(pcieCap + 0x30) / 4] & 0xfu;
    kprintf("GTSWIFI181 root-link target-gen=%u devctl2=%x linkcap=%x\\n",
            targetSpeed, d[(pcieCap + 0x28) / 4] & 0xffffu, d[(pcieCap + 0x0c) / 4]);
    if (targetSpeed != 1) {
        release(dbi); release(parf); native_wifi_stats[0] = -21; return;
    }
    d[kBusNumbers / 4] = 0x00010100;'''
assert source.count(old) == 1
source = source.replace(old,new)
old = '    // outbound iATU region 0'
assert source.count(old) == 1
source = source.replace(old, '''    // Observe the link over time before the first downstream config TLP.
    for (unsigned sample = 0; sample < 10; ++sample) {
        IOSleep(10);
        if (!(d[kPortDebug1 / 4] & (1u << 4)) ||
            (d[kPortDebug0 / 4] & 0x3f) != 0x11) {
            kprintf("GTSWIFI181 refused=unstable-link sample=%u\\n", sample);
            release(dbi); release(parf); native_wifi_stats[0] = -22; return;
        }
    }
    // outbound iATU region 0''')
source = source.replace('        native_wifi_stats[15] = config.va[0];','''        kprintf("GTSWIFI181 endpoint-read begin link-control=%x\\n", d[kLinkControl / 4]);
        __asm__ volatile("dsb sy" ::: "memory");
        native_wifi_stats[15] = config.va[0];''')
source = source.replace('static unsigned started=0;unsigned enabled=1;', 'static unsigned started=0;unsigned enabled=0;')
probe.write_text(source)
(out / 'sources/WifiProbe.cpp').write_text(source)
shutil.copyfile(previous / 'metadata/payload.img', out / 'metadata/payload.img')
shutil.copyfile(previous / 'metadata/checks.json', out / 'metadata/checks.json')
shutil.copyfile(previous / 'firmware.json', out / 'firmware.json')
config = (previous / 'firmware-final/payload-verified/EFI/UniXNU/unixnu.toml').read_text()
entries = config.split('[[entry]]')
assert len(entries) == 4
wifi = entries[1].replace('id = "xnu"', 'id = "xnu-wifi"').replace('title = "Boot"', 'title = "Boot (Wi-Fi test)"').replace('args = "', 'args = "gts-wifi=1 ')
config = '[[entry]]'.join([entries[0], entries[1], wifi, *entries[2:]])
path = out / 'metadata/unixnu.toml'
path.write_text(config)
subprocess.run(['mcopy','-o','-i',str(out / 'metadata/payload.img'),str(path),'::/EFI/UniXNU/unixnu.toml'],check=True)
