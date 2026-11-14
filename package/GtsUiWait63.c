// SPDX-License-Identifier: BSD-2-Clause-Patent
// Isolated, read-only UI wait sampling. No daemon termination or state changes.
#include <kern/thread.h>
#include <kern/task.h>
#include <kern/misc_protos.h>
#include <pexpert/pexpert.h>
#include <string.h>
extern void IOSleep(unsigned int);
extern void boot_process_capture(void);
extern void boot_process_snapshot(void);
extern void boot_ui_trace_snapshot(unsigned);
extern unsigned boot_ui_trace_role_rows(unsigned,char (*)[120],unsigned,unsigned);
extern char boot_process_rows[10][120];
extern volatile unsigned boot_process_passes,boot_process_seen;
static char rows63[32][120];
static unsigned started63;
static void capture63(void *argument,wait_result_t result) {
 (void)argument;(void)result;
 thread_set_thread_name(current_thread(),"gts-ui-wait63");
 IOSleep(60000);
 for(unsigned sample=1;sample<=20;++sample) {
  kprintf("GTSWAIT63 begin=%u\n",sample);
  // Traversal and user-page faults run only here, never on input/display/PM workloops.
  boot_process_capture();boot_process_snapshot();boot_ui_trace_snapshot(sample*20);
  kprintf("GTSWAIT63 sample=%u passes=%u seen=%u\n",sample,boot_process_passes,boot_process_seen);
  for(unsigned i=0;i<10;++i)kprintf("GTSWAIT63 process=%u %.119s\n",i,boot_process_rows[i]);
  for(unsigned role=0;role<4;++role) {
   unsigned count=boot_ui_trace_role_rows(role,rows63,32,2);
   if(count>32)count=32;
   for(unsigned i=0;i<count;++i) {
    // Export only stack/control-flow rows, never the saved general-register row.
    if(strnstr(rows63[i]," trap=",sizeof(rows63[i])))continue;
    kprintf("GTSWAIT63 role=%u %.119s\n",role,rows63[i]);
   }
  }
  if(sample<20)IOSleep(20000);
 }
 kprintf("GTSWAIT63 finished=1\n");
 thread_terminate_self();
 __builtin_unreachable();
}
void gts_ui_wait_start63(void) {
 unsigned enabled=1;PE_parse_boot_argn("gts-ui-wait",&enabled,sizeof(enabled));
 if(enabled!=1 || __sync_lock_test_and_set(&started63,1))return;
 thread_t thread=THREAD_NULL;
 kern_return_t status=kernel_thread_start(capture63,NULL,&thread);
 if(status==KERN_SUCCESS)thread_deallocate(thread);
 kprintf("GTSWAIT63 started=%d samples=20 period-ms=20000 read-only=1\n",status);
}
