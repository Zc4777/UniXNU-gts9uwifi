// SPDX-License-Identifier: BSD-2-Clause-Patent
// XNU does not link the userspace compiler runtime. Audio timeline arithmetic
// needs an exact unsigned 128-bit quotient, including the fixed-point fraction.
__uint128_t __udivti3(__uint128_t numerator,__uint128_t denominator) {
    if(!denominator)__builtin_trap();
    __uint128_t quotient=0,remainder=0;
    for(int bit=127;bit>=0;--bit) {
        const unsigned carry=(unsigned)(remainder>>127);
        remainder=(remainder<<1)|((numerator>>bit)&1);
        if(carry || remainder>=denominator) {
            remainder-=denominator;quotient|=(__uint128_t)1<<bit;
        }
    }
    return quotient;
}
