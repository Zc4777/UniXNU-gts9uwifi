# GopFramebuffer

Start with the [adaptation procedure](/porting/display) for board inputs, source changes, build integration and verification order.

Framebuffer presentation using the firmware GOP handoff.

[Source repository](https://github.com/UniXNU/GopFramebuffer).

The implementation reads the firmware framebuffer through PE_current_console and integrates with the selected MobileFramebuffer ABI. Board hooks supply display policy and GPU scanout integration.

## Integration

The catalog records implementation scope, hardware and OS requirements, board dependencies, revision, build stage, outputs, and runtime identifiers. The selected profile orders build commands by dependency.

```sh
./unixnu build kernel -D ../UniXNU-sheng
```

[Component catalog](/reference/components)


## Local gts9uwifi v48 GOP experiment

The SM-X910 iPadOS17/21H461 candidate selects GopFramebuffer19ef3a7 and binds the original Legacy family after validating its unchanged executable hash, constructor ancestry and358-entry dispatch. Device recipes reuse the existing static ABI checks with actual candidate inputs; no QEMU observation is invented. The real PE console resource backs the owned platform nub and CPU scanout path. Foreign-board power/input probes and client-vtable observers are omitted. GPU/fence capability is unavailable; BootProgress must remain disabled in this minimal integration. Host request-state sanitizer, component/object/ABI checks and canonical kernel/prelink pass; actual display registration, rendering and desktop remain hardware-pending. Device documentation: docs/36-v48原始显示族与GOP后端.md in the task output project.


Local gts9uwifi v50: runtime mode samples proved preferredScale0 despite the late unit-scale policy. Publish the explicit logical display-scale1/rotation0 in the initial chosen ADT before original display modules load. Exact v49 kernel retained; only these two own boot properties change. Hardware validation of the mode and desktop remains pending.


Local gts9uwifi v51: v50 still observed preferredScale0. Unchanged MobileGestalt reads chosen/display-scale as a four-byte integer; the encoding was correct. Add real chosen-value checkpoints and an explicit, once-per-path cache backup experiment on the already-qualified writable Data mount. Only two fixed MG cache paths, NOFOLLOW/regular-file/same-mount gates and RENAME_EXCL with preserved backup suffix; never alter preferences, keybags, original answers or validation. Production helper success/12 refusal checks and canonical kernel/package verification pass. Use the canonical device kit source, not a manually staged temporary package copy. Actual cache presence and desktop outcome remain hardware-pending.


Local gts9uwifi v52: release the early acquired text console through PE_initialize_console(kPEReleaseScreen) only during preparation of a real, validated GOP copy. Preserve USB logging; do not release without valid mapping/dimensions or in interrupt context. Bounded actual client/validation/copy/completion events and four work-loop samples distinguish frames from mere display registration. Production-helper state/refusal tests and canonical kernel/package checks pass; actual scanout and desktop remain hardware-pending. v51 hardware confirmed chosen1 and successful preserved-cache backup, with no prior FBS mode abort in the recorded window; independent liveactivitiesd abort remains.


Local gts9uwifi v53: owner photos show the real upgrade UI, then a top-to-bottom black wipe; no touch input. v52 reached accepted first swap but no completion marker. Default back to no explicit console release while tracing preparation, mapping, flush, scan and copy in the owned generated translation unit. Retain original dispatch, real buffers and refusal semantics; no GPU or touch capability is advertised. Production policy tests and canonical build/package checks pass. Hardware effect remains pending. The same-model Ubuntu port supplies Goodix Samsung16-byte/GPI-I2C and device GPU firmware/OPP references; these need XNU integration.


Local gts9uwifi v56: v55 hardware verified PID6936, IC_INFO and hundreds of actual successful HID reports, while the user still sees black/log output. Pause the existing video console with PE kPEDisableScreen before valid CPU scanout; never use the previous release/progress-init path. Record actual console_is_serial and use direct kprintf diagnostics. Classify only the owned HID interface/event-service subtree. Print existing first-eight-frame nonblack/palette stats (no added scan), bounded registry/coordinates and separated bad-frame reasons. Policy/input/power/pin ASan/UBSan and canonical ABI/build checks pass; actual display, UIKit input and desktop remain hardware pending. GPU remains unavailable.


Local gts9uwifi v142: v141 hardware passed actual Metal private rendering, direct IOSurface rendering, and sampled two-IOSurface composition (4096 destination pixels,8192 padding bytes and unchanged source allocation),with fence123/123 and no live BO/childVM after close. Registry reported no NativeGOPPresenter and no MetalPluginName. The board recipe now compiles and late-initializes the official presenter beside the existing display, sourcing its actual GOP resource and using the same board mapping policy. This bring-up adapter exposes immutable40-byte mode only through the existing qualified owner AGX connection after96 jobs; it disables new presenter clients,scanout user mappings,wait/complete operations and CPU present. Original GPU budgets and permissions remain unchanged. Current CPU display fallback remains active. v142 local validation/build are separate from pending hardware service/mode confirmation; desktop Metal is not enabled.


Local gts9uwifi v143: v142 hardware registered the actual presenter and queried2960x1848,stride11840,bytes21880320;all prior GPU phases and123/123 teardown passed. v143 adds one exact-owner mapping-only AGX handoff connection after completed fence123. It creates no GPU VM and accepts only mode RPC and a cached1MiB scanout subdescriptor with the actual GOP cache attributes. The original3 GPU-open and8 runtime-submit budgets remain;postqualification own-task import grows from64KiB to1MiB. The probe asks the GPU to clear a private BGRA green patch,blit64 rows into real scanout,verify pixels and remaining guards,hold750ms,then blit back the original snapshot and verify restoration. Timeout keeps mapping,port and GPU owners. Local tests/build are separate from pending hardware screen transfer. Desktop plugin/backboardd are still not enabled;concurrent normal display copies may cause a verification mismatch.


Local gts9uwifi v144 directly integrates backboardd Metal discovery through the actual audited IOAcceleratorES subclass and owner-signed plugin. Normal display swaps use the official GPU scanout client/presenter;no startup colour/drawing probes. Backboardd has a separate512MiB VA/64MiB BO policy and scoped continuous submission;other desktop processes remain unadmitted. Plugin load,frame counts and failures are serial logged. Original executable/trust modules and native security paths remain. Local build/policy/signature/final-image checks passed;desktop discovery,QuartzCore compatibility and sustained rendering are hardware-pending.


Local gts9uwifi v145 fixes a concrete startup dependency: GPU initialization no longer waits for a desktop frame or sleeps15s. A bounded60s readiness/worker-failure gate runs after Data/addon preparation and before launchd;only actual qualified GPU plus registered accelerator count as ready. Original plugin/monitor/addon/trust and client scope are byte-identical to144. Local deadline and actual final ARM64 gate checks passed;early hardware initialization/discovery remain pending. Backboardd-only integration is not full-system multi-process GPU qualification.

gts9uwifi v157 sets 2× logical display scaling and gives Preferences and iconservicesagent independent Metal clients. Scanout remains owned by backboardd. Package verification passed. App content and logical scaling await hardware testing.
