// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
#include <stddef.h>
static bool gtsGpuOffset85(size_t o,size_t width){return (width==4 || width==8) && !(o&(width-1)) && o<=0x40000-width;}
static bool gpuWritable85(size_t o,size_t n){
 if(!gtsGpuOffset85(o,n))return false;
 if(o>=0x20000 && o<0x21000 && n<=0x21000-o)return true;
 return n==4 && (o==0x48 || o==0x1000 || o==0x1800 || o==0x800 || o==0x804 || o==0xc00 || o==0xc04);
}
