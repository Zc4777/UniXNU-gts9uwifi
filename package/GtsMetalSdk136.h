// Only declarations absent from the pinned iOS16.5 SDK. Runtime ABI is iPadOS17.
#import <Metal/Metal.h>
#if __IPHONE_OS_VERSION_MAX_ALLOWED < 170000
static const MTLLanguageVersion MTLLanguageVersion3_1=(MTLLanguageVersion)((3u<<16)|1u);
typedef MTLArgumentAccess MTLBindingAccess;
#endif
