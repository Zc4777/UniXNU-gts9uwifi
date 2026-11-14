// SPDX-License-Identifier: GPL-2.0-only
// Samsung X910 board data from agcarbajo Ubuntu ab3240123ce64f9be08f5e225cd27f53835d0589.
#pragma once
#include <stdint.h>
static constexpr const char *gtsWlanPdc176[]={
    "{class: wlan_pdc, ss: rf, res: s4e.v, upval: 916}",
    "{class: wlan_pdc, ss: rf, res: s4e.v, dwnval: 612}",
    "{class: wlan_pdc, ss: rf, res: s4g.v, upval: 1316}",
    "{class: wlan_pdc, ss: rf, res: s4g.v, dwnval: 944}",
    "{class: wlan_pdc, ss: rf, res: s6g.v, upval: 1864}",
    "{class: wlan_pdc, ss: rf, res: s6g.v, dwnval: 1820}",
    "{class: wlan_pdc, ss: rf, res: s2g.m, enable: 0}",
    "{class: wlan_pdc, ss: rf, res: s2g.v, enable: 0}",
    "{class: wlan_pdc, ss: bb, res: pdc, enable: 1}",
    "{class: wlan_pdc, ss: bb, res: s2g.v, upval: 976}",
    "{class: wlan_pdc, ss: bb, res: s2g.v, dwnval: 512}",
    "{class: wlan_pdc, ss: bb, res: s5g.v, upval: 980}",
    "{class: wlan_pdc, ss: bb, res: s5g.v, dwnval: 420}",
};
struct GtsWlanRail176 {const char *name;uint32_t mv;};
static constexpr GtsWlanRail176 gtsWlanRails176[]={
    {"smpg5",1000},{"ldob15",1800},{"ldog3",1200},{"smpg2",980},
    {"smpe4",952},{"smpg4",1352},{"smpg6",1904}
};
