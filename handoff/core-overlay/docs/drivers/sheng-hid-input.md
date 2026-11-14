# ShengHidInput

Start with the [adaptation procedure](/porting/input) for board inputs, source changes, build integration and verification order.

sheng touch and button integration with IOHIDFamily.

[Source repository](https://github.com/UniXNU/ShengHidInput).

The implementation uses sheng touch state and the IOHIDFamily 2031.120.4 ABI. Its archive builder reads a qualified prelinked candidate and its ABI records. Board touch policy and the selected OS ABI are required inputs.

## Integration

The catalog records implementation scope, hardware and OS requirements, board dependencies, revision, build stage, outputs, and runtime identifiers. The selected profile orders build commands by dependency.

```sh
./unixnu build kernel -D ../UniXNU-sheng
```

[Component catalog](/reference/components)

For the iPadOS 26 source-build path and its current linking/runtime limits, see [public-source driver builds](/porting/migration#source-drivers). Historical iOS 17 device results do not qualify this path.


Local gts9uwifi v54: v53 hardware completed three real frame copies, followed by two requested blank frames and powerstate0. Add a board-owned Goodix GPIO-I2C source on proven SDA44/SCL45/IRQ25, checked firmware/IC_INFO, Samsung PID6936 16-byte override and real original IOHIDDevice reports. No firmware flashing, power/reset writes, fabricated input, vtable interposition or GPU claim. Restore pins after refusal/error. Protocol and production-pin ASan/UBSan tests plus exact original 207-slot HID ABI checks pass; runtime input, power/reset handoff and desktop remain pending.


Local gts9uwifi v55 hardware finding: v54 stopped stage2/-12 with SDA/SCL/IRQ ctl1 and low inputs; pull-down had been preserved. Explicit SDA/SCL 2.2k pull-up (bit13|3) is now retained across open-drain transitions, IRQ is a weak-pull-up input. After a real frame, request only board-DT L12B 1.8V/L14B 3.2V using the already hardware-verified local RPMh ACTIVE mechanism and guarded fresh commands; hold reset24 low before requests, wait15ms, release high and wait100ms. Shared rails are never disabled. Protocol, production pins and power guards pass ASan/UBSan; original HID ABI and canonical build pass. Runtime touch remains pending. No original UFS source or signed-system/authentication change.


Local gts9uwifi v56: v55 hardware verified PID6936, IC_INFO and hundreds of actual successful HID reports, while the user still sees black/log output. Pause the existing video console with PE kPEDisableScreen before valid CPU scanout; never use the previous release/progress-init path. Record actual console_is_serial and use direct kprintf diagnostics. Classify only the owned HID interface/event-service subtree. Print existing first-eight-frame nonblack/palette stats (no added scan), bounded registry/coordinates and separated bad-frame reasons. Policy/input/power/pin ASan/UBSan and canonical ABI/build checks pass; actual display, UIKit input and desktop remain hardware pending. GPU remains unavailable.


Local gts9uwifi v57: v56 hardware verified real white source frames and successful CPU presentation, followed by requested blank frames; the user still reports no touch response. 298/782 touch reads were rejected (header/point checksums), with samples consistent with a changing header during GPIO reads. Use 2us wait phases and <=3 checksum-plus-stable-header read-only snapshots before the existing single acknowledgement. Preserve all rejection checks. Re-announce only the classified owned HID event service using property-change and asynchronous registration; observe actual service open state/IDs, without claiming UIKit consumption. Production snapshot/power/pin/protocol ASan/UBSan plus exact HID ABI/canonical build pass. Hardware interaction remains pending; GPU and legitimate blank semantics are unchanged.


Local gts9uwifi v58: v57 hardware reached447 real events/bad0, but device/interface remained closed while AppleUserHIDEventService had an event user client. The selected public source distinguishes its DriverKit startup from the kernel IOHIDEventDriver report-opening callback path. Before creating the owned touch interface, add one catalogue personality for the unchanged kernel parser, constrained by the exact owned product, I2C and touch usage. Require the actual kernel parser and device-open before sending. No Apple code, DriverKit global policy or client permission change. Actual XML scope, canonical build/ABI/package checks pass; interaction/desktop remain hardware pending. Existing production input tests are inherited by exact source hashes.


Local gts9uwifi v59: v58 hardware opened device/interface/kernel parser and stopped blanking per user, but upgrade swipe still has no visible response. The reviewed reference notes missing edge-origin semantics in generic digitizer reports. Add a normal owned IOHIDEventDriver subclass, not foreign-vtable interposition: mark only real edge-start contacts through their real lift and forward the original event/options once. Exact original220-slot/264-byte parent, actual event API slots and complete public child getter are audited; only own0/1/7/198 override. Production policy/dispatch ASan/UBSan and canonical build pass. Use the actual kernel owner for the scoped personality. Runtime event fields/edge flags and UIKit response remain pending; GPU/authentication and display behavior are unchanged.
