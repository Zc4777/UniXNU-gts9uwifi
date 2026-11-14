

Local gts9uwifi v147 moves plugin entry logging ahead of super init,process filtering and IOKit export resolution,and adds +load identification and exact early-refusal reasons. Existing owner monitor uses NSBundle preflight/load errors and principal-class reporting without creating a GPU device or drawing. v146 signature refusal disappeared,but no backboardd entry was observed;root cause still unknown. Kernel/rendering/permissions unchanged,bundle remains without XML/DER entitlements. Monitor load success does not establish backboardd authorization. Hardware logs required.
