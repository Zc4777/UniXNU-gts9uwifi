// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
#include <stdint.h>
#include <stddef.h>
static constexpr unsigned GtsScanoutMappingBytes143=1048576,GtsScanoutRows143=64;
static inline bool gtsScanoutOpenAllowed143(bool ready,unsigned sent,unsigned done,bool claimed) {return ready&&sent==123&&done==123&&!claimed;}
static inline bool gtsScanoutGeometry143(uint64_t width,uint64_t height,uint64_t stride,uint64_t bytes) {
 return width&&width<=16384&&height>=GtsScanoutRows143&&stride>=width*4&&!(stride&3)&&stride<=GtsScanoutMappingBytes143/GtsScanoutRows143&&bytes>=GtsScanoutMappingBytes143;
}
static inline bool gtsScanoutGreen143(const volatile uint8_t *actual,const uint8_t *before,size_t width,size_t stride,size_t bytes,size_t *pixels,size_t *guards) {
 *pixels=0;*guards=0;if(!actual||!before||!width||width>bytes/4||stride<width*4||stride>bytes/GtsScanoutRows143)return false;
 for(size_t at=0;at<bytes;++at){bool pixel=at/stride<GtsScanoutRows143&&at%stride<width*4;uint8_t want=pixel?((at%4==1||at%4==3)?255:0):before[at];if(actual[at]!=want)return false;if(pixel){if(at%4==3)++*pixels;}else ++*guards;}return true;
}
static inline bool gtsScanoutRestored143(const volatile uint8_t *actual,const uint8_t *before,size_t bytes) {if(!actual||!before||!bytes)return false;for(size_t at=0;at<bytes;++at)if(actual[at]!=before[at])return false;return true;}
