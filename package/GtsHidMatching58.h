#pragma once
// SPDX-License-Identifier: BSD-2-Clause-Patent
// Match only this owned board input. The parser is the unchanged, already loaded Apple kernel class.
static const char gts_hid_matching58[]=R"xml(<array><dict>
<key>CFBundleIdentifier</key><string>com.apple.kernel</string>
<key>IOClass</key><string>GtsHidEdge59</string>
<key>IOProviderClass</key><string>IOHIDInterface</string>
<key>IOProbeScore</key><integer size="32">100000</integer>
<key>IOPropertyMatch</key><dict>
 <key>Product</key><string>Gts9uwifi Goodix touchscreen</string>
 <key>Transport</key><string>I2C</string>
</dict>
<key>DeviceUsagePairs</key><array><dict><key>DeviceUsagePage</key><integer>13</integer><key>DeviceUsage</key><integer>4</integer></dict></array>
<key>HIDDefaultBehavior</key><string></string>
<key>Built-In</key><true/>
<key>DisplayIntegrated</key><true/>
<key>DigitizerCollectionDispatch</key><true/>
</dict><dict>
<key>CFBundleIdentifier</key><string>com.apple.kernel</string>
<key>IOClass</key><string>GtsHidEdge59</string>
<key>IOProviderClass</key><string>IOHIDInterface</string>
<key>IOProbeScore</key><integer size="32">100000</integer>
<key>IOPropertyMatch</key><dict><key>Product</key><string>Gts9uwifi physical side keys</string><key>Transport</key><string>SPMI</string></dict>
<key>DeviceUsagePairs</key><array><dict><key>DeviceUsagePage</key><integer>12</integer><key>DeviceUsage</key><integer>1</integer></dict></array>
<key>HIDDefaultBehavior</key><string></string><key>Built-In</key><true/>
</dict></array>)xml";
