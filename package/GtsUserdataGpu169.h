// SPDX-License-Identifier: BSD-2-Clause-Patent
#include <libkern/crypto/sha2.h>
extern "C" int native_ufs_part_find(const char *,uint32_t *,uint64_t *,uint64_t *);
extern "C" int native_ufs_part_read(uint32_t,uint64_t,uint32_t,void *);
extern "C" void gts_addon_hash197(const uint8_t *,size_t,uint8_t *);
static uint64_t gtsLoad64_169(const uint8_t *p) { uint64_t v;memcpy(&v,p,8);return v; }
static uint32_t gtsLoad32_169(const uint8_t *p) { uint32_t v;memcpy(&v,p,4);return v; }
static void gtsHash169(const uint8_t *data,size_t bytes,uint8_t out[32]) {
    SHA256_CTX ctx;SHA256_Init(&ctx);SHA256_Update(&ctx,data,bytes);SHA256_Final(out,&ctx);
}
static void gtsHashLog197(const char *stage,const uint8_t digest[32],bool valid) {
    char text[65];static const char digits[]="0123456789abcdef";
    for(unsigned i=0;i<32;++i) { text[2*i]=digits[digest[i]>>4];text[2*i+1]=digits[digest[i]&15]; }
    text[64]=0;kprintf("GTSADDON197 stage=%s sha256=%s valid=%u\n",stage,text,unsigned(valid));
}
struct GtsAddonBuffer197 {
    uint8_t *data=nullptr;size_t bytes=0;
    bool allocate(size_t n) { bytes=n;data=static_cast<uint8_t *>(IOMalloc(n));return data!=nullptr; }
    ~GtsAddonBuffer197() { if(data)IOFree(data,bytes); }
    void retain() { data=nullptr;bytes=0; }
};
static const uint8_t gtsBootHash197[32]={0xa0,0x4f,0x27,0x7e,0xf8,0xcc,0x39,0x42,0x2e,0x0c,0x2b,0x78,0xcb,0xff,0x32,0x01,0xc3,0xb6,0x88,0x33,0xd3,0xa6,0x78,0xc8,0x22,0xe1,0x79,0x53,0x3b,0x3e,0x11,0x07};
static constexpr uint64_t gtsBootBytes197=13793736ULL;
static constexpr uint64_t gtsBootRamdisk197=1490944ULL;
static constexpr uint64_t gtsBootAddon197=13565952ULL;
// This board's AP contains an uncompressed FAT ramdisk. The packer preserves
// this contiguous addon allocation and checks it against these signed inputs.
// Reading boot is read-only; every recovered byte is authenticated before use.
static const uint8_t *gtsReloadBoot197(GtsAddonBuffer197 &owned) {
    uint32_t lun=0;uint64_t first=0,blocks=0;
    if(!native_ufs_part_find("boot",&lun,&first,&blocks)) {
        kprintf("GTSADDON197 stage=reload error=missing-boot\n");return nullptr;
    }
    GtsAddonBuffer197 header;
    if(!header.allocate(4096) || !native_ufs_part_read(lun,first,1,header.data))return nullptr;
    const uint8_t *h=header.data;
    const uint64_t kernel=gtsLoad32_169(h+8),ramdisk=gtsLoad32_169(h+16);
    if(memcmp(h,"ANDROID!",8) || gtsLoad32_169(h+36)!=4096 || gtsLoad32_169(h+40)!=2 ||
       !kernel || kernel>4*1024*1024 || ramdisk!=84*1024*1024 ||
       4096+((kernel+4095)&~4095ULL)!=gtsBootRamdisk197 ||
       gtsBootRamdisk197+ramdisk>blocks*4096 ||
       gtsBootAddon197<gtsBootRamdisk197 || gtsBootBytes197>gtsBootRamdisk197+ramdisk-gtsBootAddon197) {
        kprintf("GTSADDON197 stage=reload error=boot-layout\n");return nullptr;
    }
    const uint64_t begin=gtsBootAddon197&~4095ULL,skip=gtsBootAddon197-begin;
    const uint64_t allocation=(skip+gtsBootBytes197+4095)&~4095ULL;
    if(begin>blocks*4096 || allocation>blocks*4096-begin || !owned.allocate(allocation))return nullptr;
    for(uint64_t at=0;at<allocation;) {
        const uint32_t n=uint32_t((allocation-at)/4096>128?128:(allocation-at)/4096);
        if(!native_ufs_part_read(lun,first+begin/4096+at/4096,n,owned.data+at)) {
            kprintf("GTSADDON197 stage=reload error=read offset=%llu\n",at);return nullptr;
        }
        at+=uint64_t(n)*4096;
    }
    const uint8_t *result=owned.data+skip;uint8_t digest[32];
    gts_addon_hash197(result,gtsBootBytes197,digest);
    const bool valid=!memcmp(digest,gtsBootHash197,32);
    gtsHashLog197("boot-ufs",digest,valid);
    if(!valid)return nullptr;
    kprintf("GTSADDON197 stage=reload lun=%u first=%llu offset=%llu bytes=%llu verified=1\n",
            lun,first,gtsBootAddon197,gtsBootBytes197);
    return result;
}
extern "C" __attribute__((noinline)) int gts_userdata_gpu169(const uint8_t **addon,uint64_t *bytes) {
    constexpr uint64_t Offset=9457106944ULL,Size=9399272,Padded=(Size+4095)&~4095ULL;
    static const uint8_t Expected[32]={0xa5,0xff,0xcf,0xe9,0xfe,0x37,0xfc,0x4f,0xd0,0x13,0x01,0x54,0x60,0x51,0x46,0xe2,0x82,0x89,0x37,0xae,0x28,0x15,0xdf,0xfb,0x54,0xa8,0x84,0x05,0xa3,0xf1,0xe8,0x49};
    if(!addon || !bytes || !*addon)return -1;
    const uint8_t *boot=*addon;const uint64_t bootBytes=gtsBootBytes197;
    GtsAddonBuffer197 recovered;
    uint8_t digest[32];bool bootValid=false;
    if(*bytes==bootBytes) {
        gtsHash169(boot,bootBytes,digest);
        gtsHashLog197("boot-kernel",digest,!memcmp(digest,gtsBootHash197,32));
        gts_addon_hash197(boot,bootBytes,digest);
        bootValid=!memcmp(digest,gtsBootHash197,32);
        gtsHashLog197("boot-native",digest,bootValid);
    }
    if(!bootValid) {
        const uint8_t *good=gtsReloadBoot197(recovered);
        if(!good)return -1;
        if(*bytes==bootBytes) {
            uint64_t first=bootBytes,last=0,different=0;
            for(uint64_t i=0;i<bootBytes;++i)if(boot[i]!=good[i]) {
                if(first==bootBytes)first=i;last=i;++different;
            }
            kprintf("GTSADDON197 stage=recovered different=%llu first=%llu last=%llu\n",different,first,last);
            if(different)kprintf("GTSADDON197 first-byte old=%02x new=%02x\n",boot[first],good[first]);
        }
        boot=good;
    }
    if(memcmp(boot,"NGPUADD2",8) || gtsLoad32_169(boot+8)!=18 || gtsLoad64_169(boot+16)!=bootBytes)return -1;
    uint32_t lun=0;uint64_t first=0,blocks=0;
    if(!native_ufs_part_find("userdata",&lun,&first,&blocks) ||
       first!=3626496 || blocks!=62275574ULL+1-first)return -1;
    GtsAddonBuffer197 header;
    if(!header.allocate(4096) || !native_ufs_part_read(lun,first,1,header.data))return -1;
    const uint8_t *h=header.data;
    if(memcmp(h,"SHNGROOT",8) || gtsLoad32_169(h+8)!=2)return -1;
    const uint32_t count=gtsLoad32_169(h+12);
    if(count==4) { *addon=boot;*bytes=bootBytes;recovered.retain();return 0; }
    if(count!=5)return -1;
    gtsHash169(h,4064,digest);
    const uint8_t *entry=h+24+4*128;
    if(memcmp(digest,h+4064,32) || memcmp(entry,"GpuBootstrap169",16) ||
       gtsLoad64_169(entry+32)!=Offset || gtsLoad64_169(entry+40)!=Size ||
       gtsLoad32_169(entry+48)!=4096 || gtsLoad32_169(entry+52)!=3 ||
       memcmp(entry+56,Expected,32) || gtsLoad64_169(h+16)<Offset+Size ||
       Offset+Padded>blocks*4096)return -1;
    GtsAddonBuffer197 extra;
    if(!extra.allocate(Padded))return -1;
    for(uint64_t at=0;at<Padded;) {
        const uint32_t n=uint32_t((Padded-at)/4096>128?128:(Padded-at)/4096);
        if(!native_ufs_part_read(lun,first+Offset/4096+at/4096,n,extra.data+at))return -1;
        at+=uint64_t(n)*4096;
    }
    gtsHash169(extra.data,Size,digest);
    if(memcmp(digest,Expected,32) || memcmp(extra.data,"NGPUADD2",8) ||
       gtsLoad32_169(extra.data+8)!=2 || gtsLoad64_169(extra.data+16)!=Size)return -1;
    const uint64_t mergedBytes=bootBytes+Size-24;
    GtsAddonBuffer197 merged;
    if(!merged.allocate(mergedBytes))return -1;
    memcpy(merged.data,boot,bootBytes);memcpy(merged.data+bootBytes,extra.data+24,Size-24);
    gts_addon_hash197(merged.data,bootBytes,digest);
    const bool copyValid=!memcmp(digest,gtsBootHash197,32);
    gtsHashLog197("copy",digest,copyValid);
    if(!copyValid)return -1;
    const uint32_t mergedCount=20;
    memcpy(merged.data+8,&mergedCount,4);memcpy(merged.data+16,&mergedBytes,8);
    *addon=merged.data;*bytes=mergedBytes;merged.retain();
    kprintf("GTSFRESH169 bootstrap=1 files=%u bytes=%llu\n",mergedCount,mergedBytes);
    return 1;
}
