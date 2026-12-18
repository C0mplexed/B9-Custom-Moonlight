#include "b9_smp_clock.h"
#include <assert.h>
#include <stdio.h>
int main(void) {
    B9SmpClock c = {0};
    assert(b9_smp_clock_next(&c, 1000000000) == 1000000000);
    assert(b9_smp_clock_next(&c, 1020000000) == 1032000000);
    assert(b9_smp_clock_next(&c, 1068000000) == 1064000000);
    /* A rejected feed still consumes a frame time; no retry. */
    assert(b9_smp_clock_next(&c, 1080000000) == 1096000000);
    assert(b9_smp_clock_next(&c, 1600000000) == 1600000000);
    assert(b9_smp_clock_next(&c, 1590000000) == 1632000000);
    c = (B9SmpClock){0};
    assert(b9_smp_clock_next(&c, 200000000) == 200000000);
    puts("B9 AC3 sample clock tests passed");
    return 0;
}
