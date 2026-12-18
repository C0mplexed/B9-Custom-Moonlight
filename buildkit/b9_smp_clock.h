/* B9 AC3 sample clock; times in nanoseconds, same epoch as SMP video PTS.
 * Used only for complete 1536-sample AC3 access units at 48 kHz.
 * Recover from a long source gap without pushing timestamps backwards.
 */
#ifndef B9_SMP_CLOCK_H
#define B9_SMP_CLOCK_H
#include <stdbool.h>
#include <stdint.h>
#define B9_AC3_FRAME_NS UINT64_C(32000000)
#define B9_AC3_REANCHOR_NS UINT64_C(250000000)
typedef struct {
    bool initialized;
    uint64_t next_pts;
} B9SmpClock;

static inline uint64_t b9_smp_clock_next(B9SmpClock *clock, uint64_t wall_pts) {
    if (!clock->initialized ||
        (wall_pts > clock->next_pts && wall_pts - clock->next_pts > B9_AC3_REANCHOR_NS)) {
        clock->initialized = true;
        clock->next_pts = wall_pts;
    }
    uint64_t pts = clock->next_pts;
    clock->next_pts += B9_AC3_FRAME_NS;
    return pts;
}
#endif
