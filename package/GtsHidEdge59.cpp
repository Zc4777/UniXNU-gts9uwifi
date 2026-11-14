// SPDX-License-Identifier: BSD-2-Clause-Patent
#include "OriginalHidEventDriverABI.h"
#include "GtsEdgePolicy59.h"
#include <IOKit/IOLib.h>
class GtsHidEdge59:public IOHIDEventDriver {
 OSDeclareDefaultStructors(GtsHidEdge59)
 GtsEdgePolicy59 policy;
 unsigned reports=0,tagged=0;
 bool mark(IOHIDEvent *event){
  if(event->getType()!=11)return false;
  unsigned id=event->getIntegerValue(0xb0005,0),mask=event->getIntegerValue(0xb0007,0);
  bool touch=event->getIntegerValue(0xb0009,0)!=0;
  int32_t x=event->getFixedValue(0xb0000,0),y=event->getFixedValue(0xb0001,0);
  bool edge=policy.mark(id,mask,touch,x,y);
  if(edge)event->setIntegerValue(0xb0007,mask|0x800,0);
  if(reports<16)kprintf("GTSEDGE59 contact id=%u mask=%x touch=%u xy=%d/%d edge=%u\n",id,mask,touch,x,y,edge);
  return edge;
 }
public:
 void dispatchEvent(IOHIDEvent *event,IOOptionBits options) override {
  if(event && event->metaCast("IOHIDEvent") && event->getType()==3)kprintf("GTSKEY64 native-keyboard-event=1 options=%x\n",options);
  bool edge=false;
  if(event && event->metaCast("IOHIDEvent") && event->getType()==11){
   OSArray *children=event->getChildren();
   if(children && children->metaCast("OSArray")){
    unsigned count=children->getCount();
    if(count<=32){for(unsigned i=0;i<count;++i){OSObject *child=children->getObject(i);if(child && child->metaCast("IOHIDEvent"))edge=mark(static_cast<IOHIDEvent *>(child))||edge;}}
    else ++policy.rejected;
    if(edge){unsigned mask=event->getIntegerValue(0xb0007,0);event->setIntegerValue(0xb0007,mask|0x800,0);}
   }else if(!children)edge=mark(event);
  }
  if(edge)++tagged;
  if(reports++<16 || reports%100==0)kprintf("GTSEDGE59 dispatch=%u type=%u tagged=%u begin=%u edge-begin=%u rejected=%u\n",reports,event?event->getType():0,tagged,policy.begins,policy.edgeBegins,policy.rejected);
  IOHIDEventDriver::dispatchEvent(event,options);
 }
};
OSDefineMetaClassAndStructors(GtsHidEdge59,IOHIDEventDriver)
__asm__(".globl _gts_edge_static_init59\n.set _gts_edge_static_init59, __GLOBAL__sub_I_GtsHidEdge59.cpp");
