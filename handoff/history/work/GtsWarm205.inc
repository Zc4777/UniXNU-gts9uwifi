struct PrimeArgs205 {std::string root;};
static bool firstFrame205;
static uint64_t millis205(){return clock_gettime_nsec_np(CLOCK_UPTIME_RAW)/1000000;}
static void *prime205(void *opaque) {
 const std::string root=static_cast<PrimeArgs205 *>(opaque)->root;
 delete static_cast<PrimeArgs205 *>(opaque);
 pthread_setname_np("gts-metal-prime");
 pthread_set_qos_class_self_np(QOS_CLASS_BACKGROUND,0);
 // The desktop never waits for priming. Start only after an actual GPU copy
 // reached the panel, then leave two quiet seconds after the last submission.
 while(!__atomic_load_n(&firstFrame205,__ATOMIC_ACQUIRE))usleep(100000);
 uint64_t quiet=0;
 for(;;){const uint64_t now=millis205();
  if(native_bridge_metal_recent_commits(250000)){quiet=0;}
  else if(!quiet)quiet=now;
  else if(now-quiet>=2000)break;
  usleep(100000);
 }
 @autoreleasepool {@try {
  line144("GTSWARM205 start scope=QuartzCore idle-only=1 persistent=1");
  // The embedded list names just this OS's QuartzCore animation library. No
  // system directory scan and no fixed boot delay are needed.
  prime::run(device144,root,0,std::string(),false);
  char line[180];snprintf(line,sizeof line,"GTSWARM205 done libraries=%u/%u made=%u resumed=%u",
   native_prime_libraries_done,native_prime_libraries_total,native_prime_made,native_prime_functions_resumed);
  line144(line);
 } @catch(NSException *exception){
  char line[180];snprintf(line,sizeof line,"GTSWARM205 exception %.130s",exception.name.UTF8String?:"unknown");line144(line);
 }}
 return nullptr;
}
static void *telemetry205(void *) {
 pthread_setname_np("gts-metal-stats");
 pthread_set_qos_class_self_np(QOS_CLASS_UTILITY,0);
 for(unsigned sample=0;sample<24;++sample){
  sleep(10);
  @autoreleasepool {
   char table[8192]={};native_bridge_metal_telemetry(table,sizeof table);
   char *save=nullptr;
   for(char *row=strtok_r(table,"\n",&save);row;row=strtok_r(nullptr,"\n",&save)){
    const bool wanted=!strncmp(row,"T pipeline ",11)||!strncmp(row,"T compile ",10)||
      !strncmp(row,"VP ",3)||!strncmp(row,"SC ",3)||!strncmp(row,"SCb ",4)||
      !strncmp(row,"PR compiling=",13)||!strncmp(row,"FL ",3);
    if(wanted){char line[224];snprintf(line,sizeof line,"GTSMETAL205 process=%s sample=%u %.150s",getprogname()?:"?",sample+1,row);line144(line);}
   }
  }
 }
 return nullptr;
}
static void startBackground205(const char *root,bool desktop) {
 pthread_t stats;if(!pthread_create(&stats,nullptr,telemetry205,nullptr))pthread_detach(stats);
 if(!desktop)return;
 pthread_attr_t attr;pthread_attr_init(&attr);pthread_attr_setstacksize(&attr,8u<<20);
 PrimeArgs205 *args=new PrimeArgs205{root};pthread_t worker;
 const int status=pthread_create(&worker,&attr,prime205,args);
 if(!status)pthread_detach(worker);else delete args;
 pthread_attr_destroy(&attr);
 char line[120];snprintf(line,sizeof line,"GTSWARM205 queued=%u waits-for-first-frame=1 scope=QuartzCore",unsigned(!status));line144(line);
}
