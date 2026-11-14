# ShengUfs

SM8550 UFS transport and sheng persistent storage.

The historical native UFS root qualification applies to the iOS 17 path.

Build and interface details: [documentation](https://unixnu.com/drivers/sheng-ufs). Component sources and dependencies: [catalog](https://unixnu.com/reference/components).

UniXNU's `scripts/build-sheng-source-drivers.py --with-storage-family`
compiles this driver and public IOStorageFamily 337.100.1 against XNU 12377
for arm64e iOS 26. Verified-root read policy remains enabled. These archives
still require family/APFS linkage and device qualification; they do not establish
an iPadOS 26 root boot. See the [migration procedure](https://unixnu.com/porting/migration#source-drivers).

The arm64e `build-arm-driver.py ShengUfs` entry now selects
`build-sheng-source-storage.py`. It builds a deferred public-source
IOBlockStorageDevice adapter and the board's SourceStorage runtime. The runtime
loads the original IOStorageFamily and APFS, checks the original base class
size, authenticates the 23F84 policies, registers the source classes, and starts
NativeUfs on the platform root. Its runtime metadata has a separate name and
inherits the original storage metaclass; its C++ class name is preserved for
compiler-generated arm64e pointer authentication.

`native-source-storage=1 native-ufs-root=1` selects this path. The root policy
tables travel in `kernel.macho.vroot`; only the owner public anchor is linked
into the kernel. This implementation has not been built or run since the
request to stop testing. Class size equality alone does not establish virtual
interface compatibility. The previous iOS 17 qualification does not apply.

SM-X910 bring-up (v25, 2026-11-10): v24 confirms inherited PCS_READY=0xd,
but Hibern8 exit still raises UIC DL error 0x80008008 before DMA. After PCS
readiness, restore TX0/RX0/RX1 symbol muxes only from the documented SM8550
BI_TCXO parent (2) to PHY (0), preserving other bits and checking readback.
Unknown parents are rejected before writes. UFSSYM25 records all muxes and
read-only UniPro RCG state. This has not yet established a working UFS link.
Reference: Linux drivers/clk/qcom/gcc-sm8550.c, symbol parent maps 10-12.

v26: v25 UFSSYM25 confirms symbol parents=PHY but UniPro RCG CFG=1
(XO/1), while inherited PA gear=5. Only after both TX lanes confirm Hibern8,
restore this known parked clock to GPLL0_MAIN/2=300MHz and synchronize local
DME 1us/40ns timing to 300/12 with readbacks before exit. UTP AXI timing
is now established before wake. Unknown clock encodings or refused writes
stop bring-up. Hardware UFS success remains unverified.

v26 hardware: UniPro restored, Hibern8 exit and NOP/DMA completed; the
remaining failure is LUN0 NOT READY 02/04/02 with device power=0x33.
v27 resumes the device separately: query power, send SSU ACTIVE (0x10)
to Device W-LUN 0xd0 for sleep/powerdown only, then require power0x11 before
TUR. At most three completed UNIT ATTENTION attempts; any timeout stops.
No media data accompanies this management command. Root boot remains
unverified until a new hardware capture confirms readiness and reads.

v27 hardware: SSU to Device W-LUN d0 times out at10s with doorbell1,
OCSf; NOP/query work and UIC remains error-free. v28 is a diagnostic build:
bounded SPMI v7 EE0 observer reads sample the candidate PM8550 L17 register
identity/status/voltage/mode/enable before SSU, and query fDeviceInit.
SID1/PID50 is logged as a candidate, not assumed qualified. No PMIC write
channel is mapped, and no regulator voltage/enable is changed. Supply loss
is a hypothesis; neither rail state nor root boot is yet established.

v28 hardware: fDeviceInit=0; candidate SID1/PID50 is absent from the exposed
SPMI map, so no rail state was learned. SSU still times out. v29 uses the
board's stock RPMh ldob17 resource: bounded cmd-db lookup, DRV2 v3 only,
qualified idle ACTIVE TCS0..2 with IRQ disabled, polled completion for 2504mV,
HPM7 and enable1 before SSU. Sleep/wake TCSes are preserved. Failure leaves
an in-flight vote intact and stops bring-up. This implements missing supply
restoration; its effect on this hardware is not yet verified.

v29 hardware stopped before voting: cmd-db valid but resource absent because
its implementation selected ARC type3 instead of VRM type4. v30 corrects
both header and address type checks against Linux include/soc/qcom/cmd-db.h
(ARC3/VRM4/BCM5). No v29 power request was sent. Tests now include ARC then
VRM headers, valid4 and rejected3 address types. UFSPWR30 records any active
slot/IRQ guard rejection. Supply recovery and root boot remain unverified.

v30 hardware found ldob17 at0x42700 and RSCv3. Voltage vote command
status0x10101 showed issued/completed but masked IRQ_STATUS stayed0; the
old poll incorrectly required IRQ. v31 polls fresh ISSUED+COMPL and idle
TCS instead. Every vote uses a distinct command with both status bits clear
before trigger, so stale completion is rejected. IRQs remain disabled and
only an actual pending completion is acknowledged. Root boot is unverified.

v31 hardware confirms UFS power33->11, SSU/TUR success and GPT/userdata
reads. Root manifest is absent from current device userdata. v32 supplies a
paired complete OS/SystemOS root image with2 signed header policies and2
hash-table objects, replaces zero policy placeholders with a per-device owner
public anchor, and selects the original OS UUID. Full original images were
verified by the C RSA/block verifier on host. This does not establish device
root authentication or a successful userland boot. User authorized userdata
replacement; never infer that it was flashed merely from package generation.

v34 hardware: root manifest0, two signed policies verify0, SystemOS block
publication succeeds; its APFS IOMedia never appears because duplicate
kernel IOStorageFamily classes prevent the original family/APFS from loading.
v35 omits source IOStorageFamily compilation and binds NativeUfs to the
unchanged original 21H461 IOBlockStorageDevice. The cache hash,144-byte base
size and original method vtable slots were audited on host. Real VerifiedRoot
remains linked. Existing userdata is retained. Hardware mount is unverified.

v35 hardware: original IOStorageFamily and APFS load successfully. Both SystemOS and OS signed volumes ready; no storage-family duplicate failure. Root wait still matches IOResources/boot-uuid-media, which is not published. v36 uses the existing standard chosen/root-matching IOMedia IOPropertyMatch UUID mechanism. Existing OS UUID, verified policies, root data, original-family kernel and all other ADT properties retained. No kernel source change or new compile claimed. Boot-only package; userdata must remain untouched. Hardware root mount remains unverified.

v36 hardware: OS root selected by chosen/root-matching; APFS mount-complete then rootvp not authenticated. Owner audit/trust had remained disabled in device defconfig. v37 enables existing owner-root audit/trust and binds mounted dev_t major/minor to exactly one IOMedia UUID and its authenticated NativeUfsBlock ancestor. Requires online window and vr_open signed policy; every block read remains verified. Reject missing/duplicate/invalid media, unrelated provider, wrong UUID, depth overflow and unstable iterator. Existing BSD read-only mount requirement remains. No Apple root authentication result rewritten, no unconditional success. Add USB decision logs. Keep v36 root-match payload and v35 original storage ABI; userdata unchanged. Build/host checks do not establish hardware acceptance.

v37 hardware: UFSROOT37 matches1/depth9/signed1; OWNERROOT37 apple80/owner1/readonly1, mounted dev equals selected dev. Signed root accepted. OS mount complete; launchd and dyld signature rejection CT policy0 causes PID1 SIGKILL. Boot trust bundle contains only original SystemOS module76 entries, lacks original OS StaticTrustCache2478 entries. v38 uses project bundle-ipsw-trust.py, original static module first then original system module. Inputs are exact board-pinned 21H461 IM4P hashes; modules copied unchanged, no entries invented or binaries modified. Keep AMFI enforcing, existing runtime, two root policies, v36 root-match, v37 kernel. No kernel recompile required for trust sidecar correction; root image/userdata untouched. Hardware process acceptance remains unverified.

v38 hardware: root authentication accepted and original launchd/dyld enter libignition. Preboot lookup role0x10 fails; no dyld shared cache then missing libSystem.B.dylib exits PID1. Device config still disabled existing owner SystemOS mount/startup/boot-manifest/cache-carrier paths. v39 enables this existing path: authenticate actual readonly OS root, resolve unique signed SystemOS by UUID, mount readonly at /private/preboot, verify actual mounted dev matches selected and signature, recheck root, publish owner-domain OS+SystemOS manifest then select dyld startup mode. Cache carrier authorization remains restricted to exact OS/SystemOS UUIDs, readonly APFS and expected parent directory. Reuse project's existing NativeVirtioBlock signed-volume resolver for legacy UFS; add expected-UUID policy digest query and iterator stability refusal. Original trust modules, AMFI, read verification and userdata retained. Hardware cache mount and launchd continuation unverified.

v39 hardware: SystemOS stage6/status0/authorized1/readonly1/devices equal/root recheck1/flags8; original launchd executes boot jobs. Data missing makes /private/var readonly; tzinit exits30 and panics. v40 adds maintained RamBlock component and owner Data mount using actual public macOS-grown 3GiB packed seed, UUID BD53A15B-2578-457C-96A0-CB299BE94D25, encoded SHA6f984785..., SHNGSEED2 identitycf868221.... GitHub artifact zip SHA2190abc... checked, original OS/SystemOS image hashes match our deployed images; only Data extracted, no third-party root policies/keys used. APFS NXSB/volume checksums, capacity and UUID verified. Exact bounded store window3a63fde..3b23ff6 leaves1GiB log reserve and stays clear of signed root. Existing root/AMFI authorization remains. Normal boot persist2 without reset resumes Data. FIRST-INIT payload adds reset1 and intentionally recreates Data; use only once, then switch normal boot before next boot. Root image/userdata is not reflashed; guest initializes and writes only the qualified tail window, as authorized by user's prior userdata replacement permission. Both hardware Data mount and persistence unverified.


2026-11-10 gts9uwifi diagnostics: healthy transfers log only first32/every4096; failed transfers, nonzero OCS and >=10ms commands remain visible. Real command/queue fault harness and sampling checks pass ASan/UBSan; hardware speed impact unmeasured. No DMA/authorization/window changes.
