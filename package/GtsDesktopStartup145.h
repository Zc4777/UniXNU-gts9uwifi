// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
// 60s maximum. The caller supplies actual readiness,worker completion and sleep.
template<class Ready,class Finished,class Sleep> static unsigned gtsStartupWait145(Ready ready,Finished finished,Sleep sleep,unsigned *polls) {
 *polls=0;for(unsigned i=0;i<600;++i){if(ready())return 1;if(finished())return 2;sleep();++*polls;}return ready()?1:3;
}
