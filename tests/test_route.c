#include "route.h"
#include <assert.h>
#include <stdio.h>

static void check(Table t, Query q, int expected) {
    for (Algorithm a = DFS; a < N_ALG; ++a) {
        Prepared p = prepare(t, a);
        Result r;
        search(t, p, a, q, UINT64_MAX, &r);
        assert(!r.capped && valid_path(t,q,&r) && r.arrival == expected);
        release(p);
    }
}
int main(void) {
    Ride rides[] = {{1,2,493,500,2,0}, {0,1,480,490,1,0}, {1,2,492,496,3,0},
                    {0,2,480,510,4,1}, {0,2,1439,1450,5,1}, {0,2,480,510,6,0}};
    Table t = {4,6,rides};
    check(t,(Query){0,2,480},500);  /* First boarding at t0; transfer exactly 3. */
    check(t,(Query){0,2,481},1450); /* Missed departure and midnight. */
    check(t,(Query){0,3,480},NO_ROUTE);
    check(t,(Query){2,2,480},480);
    check(t,(Query){0,2,1440},NO_ROUTE);
    Ride stay[] = {{0,1,480,490,1,0}, {1,2,492,500,1,0}, {0,2,480,500,1,0}};
    check((Table){3,2,stay},(Query){0,2,480},NO_ROUTE);
    check((Table){3,3,stay},(Query){0,2,480},500);
    for (int i = 0; i < 3; ++i) {
        Ride tmp = rides[i]; rides[i] = rides[5-i]; rides[5-i] = tmp;
    }
    check(t,(Query){0,2,480},500);
    check((Table){3,1,rides},(Query){0,2,480},510);
    Prepared p = prepare(t,DFS);
    Result r;
    search(t,p,DFS,(Query){0,2,480},1,&r);
    assert(r.capped && r.checks == 1);
    release(p);
    puts("Routing checks passed: boarding, transfers, ties, path, midnight, order, cap, through ride.");
    return 0;
}
