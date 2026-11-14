// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
// Exact build fixture attestation, not a general AIR parser. The real LLVM21
// artifact is a 0x0b17c0de wrapper, supported by metal2vulkan's container parser.
// Values extracted from the actual signed ARM64 library accessors, verified
// against the build artifact and decoded with LLVM21 before packaging.
static constexpr char GtsBridgeRuntime124[]="939a5c427c1c06305d39fa935e91f637";
static constexpr size_t GtsBridgeAirBytes124=7696;
static constexpr uint8_t GtsBridgeAirSha124[32]={0x18,0x6a,0x00,0xaa,0x41,0x43,0x95,0xf0,0xdd,0xf4,0x9c,0x55,0xe9,0x97,0x41,0xeb,0x91,0x4f,0x46,0xa3,0xc4,0xa2,0x81,0x16,0x3d,0x76,0x7e,0x2c,0x96,0x10,0x01,0x77};
static unsigned gtsBridgeIdentity124(const char *runtime,const uint8_t *air,size_t bytes) {
 if(!runtime || strcmp(runtime,GtsBridgeRuntime124))return 1;
 if(!air || bytes!=GtsBridgeAirBytes124)return 2;
 unsigned char digest[CC_SHA256_DIGEST_LENGTH];
 if(!CC_SHA256(air,(CC_LONG)bytes,digest) || memcmp(digest,GtsBridgeAirSha124,sizeof digest))return 3;
 return 0;
}
