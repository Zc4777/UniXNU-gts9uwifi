from pathlib import Path
import shutil

workspace = Path(__file__).resolve().parents[1]
out = workspace / 'work/wifi180'
for name in ('kernel', 'metadata', 'sources'):
    (out / name).mkdir(parents=True, exist_ok=True)
for name in ('payload.img', 'checks.json'):
    shutil.copyfile(workspace / 'work/wifi179/metadata' / name, out / 'metadata' / name)
probe = Path.home() / 'unixnu-work/UniXNU-gts9uwifi/package/WifiProbe.cpp'
source = (workspace / 'work/wifi178/sources/WifiProbe.cpp').read_text()
changes = [
    ('    IOSleep(20000); // existing GPU/RPMh initialization and ADSP owner start first',
     '''    unsigned delay = 75;
    PE_parse_boot_argn("gts-wifi-delay", &delay, sizeof(delay));
    if (delay < 20 || delay > 300) delay = 75;
    kprintf("GTSWIFI180 scheduled delay-seconds=%u\\n", delay);
    IOSleep(delay * 1000);'''),
    ('    IOSleep(5);\n    // PERST#', '    IOSleep(5);\n    kprintf("GTSWIFI180 phase=wlan-reset\\n");\n    // PERST#'),
    ('    g[kCollapse / 4] &=', '    kprintf("GTSWIFI180 phase=gdscr-vote\\n");\n    g[kCollapse / 4] &='),
    ('    if (power != 3)', '    kprintf("GTSWIFI180 power-domains=%x\\n", power);\n    if (power != 3)'),
    ('    g[(kAuxRcg + 4) / 4]', '    kprintf("GTSWIFI180 phase=clock-sources\\n");\n    g[(kAuxRcg + 4) / 4]'),
    ('    Window clkref = {};', '    kprintf("GTSWIFI180 phase=clock-reference\\n");\n    Window clkref = {};'),
    ('    if (off & ~(1u << 4))', '    kprintf("GTSWIFI180 clocks-off-mask=%x\\n", off);\n    if (off & ~(1u << 4))'),
    ('    Window parf = {}, dbi = {};', '    kprintf("GTSWIFI180 phase=parf-config\\n");\n    Window parf = {}, dbi = {};'),
    ('    Window phy = {};', '    kprintf("GTSWIFI180 phase=phy-start\\n");\n    Window phy = {};'),
    ('    // qcom_pcie_post_init_2_7_0 and', '''    // Do not touch DBI while the PHY pipe branch still reports CLK_OFF.
    const bool pipeReady = waitClear(&g[kBranches[4] / 4], 1u << 31, 100);
    kprintf("GTSWIFI180 phy-ready=%u pipe-ready=%u\\n", ready, pipeReady);
    if (!pipeReady) { release(dbi); release(parf); native_wifi_stats[0] = -15; return; }

    kprintf("GTSWIFI180 phase=dbi-config\\n");
    // qcom_pcie_post_init_2_7_0 and'''),
    ('    f[kParfLtssm / 4] |= 1u << 8;', '    kprintf("GTSWIFI180 phase=link-train\\n");\n    f[kParfLtssm / 4] |= 1u << 8;'),
    ('        for (unsigned i = 0; i < 5 && !(a[0x04 / 4] & (1u << 31)); ++i) IODelay(10);\n        native_wifi_stats[15] = config.va[0];',
     '''        unsigned i = 0;
        for (; i < 5 && !(a[0x04 / 4] & (1u << 31)); ++i) IODelay(10);
        const bool atuReady = (a[0x04 / 4] & (1u << 31)) != 0;
        const bool linkReady = (d[kPortDebug1 / 4] & (1u << 4)) &&
                               (d[kPortDebug0 / 4] & 0x3f) == 0x11;
        kprintf("GTSWIFI180 phase=endpoint-config atu-ready=%u link-ready=%u\\n", atuReady, linkReady);
        if (!atuReady || !linkReady) {
            native_wifi_stats[0] = -19;
            release(config); release(atu); release(dbi); release(parf);
            return;
        }
        native_wifi_stats[15] = config.va[0];'''),
]
for old, new in changes:
    assert source.count(old) == 1, old
    source = source.replace(old, new)
probe.write_text(source)
(out / 'sources/WifiProbe.cpp').write_text(source)
