#define _POSIX_C_SOURCE 200809L
#include "route.h"
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

/* Read the scenario stream produced by experiments/run.py. */
static uint64_t now_ns(void) {
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts)) { perror("clock_gettime"); exit(1); }
    return (uint64_t)ts.tv_sec * 1000000000u + ts.tv_nsec;
}

int main(int argc, char **argv) {
    int v, m, nq, reps;
    uint64_t cap;
    int demo = argc == 2 && strcmp(argv[1], "--demo") == 0;
    if (scanf("%d%d%d%d%"SCNu64, &v, &m, &nq, &reps, &cap) != 5 ||
        v < 1 || v > MAX_STOPS || m < 1 || nq < 1 || reps < 1) return 2;
    Ride *rides = calloc(m, sizeof *rides);
    Query *queries = calloc(nq, sizeof *queries);
    if (!rides || !queries) return 2;
    for (int i = 0; i < m; ++i) {
        Ride *e = &rides[i];
        if (scanf("%d%d%d%d%d%d",&e->from,&e->to,&e->dep,&e->arr,&e->trip,&e->mode) != 6 ||
            e->from < 0 || e->from >= v || e->to < 0 || e->to >= v ||
            e->dep < 0 || e->arr <= e->dep || e->arr > 1000000000) return 2;
    }
    for (int i = 0; i < nq; ++i) {
        Query *q = &queries[i];
        if (scanf("%d%d%d", &q->source,&q->target,&q->start) != 3 ||
            q->source < 0 || q->source >= v || q->target < 0 || q->target >= v ||
            q->start < 0 || q->start > 1000000000) return 2;
    }
    Table t = {v, m, rides};
    const char *names[] = {"DFS", "BF", "CSA"};
    for (int rep = 0; rep < reps; ++rep) {
        Prepared p[N_ALG];
        uint64_t prep[N_ALG];
        for (int i = 0; i < N_ALG; ++i) {
            Algorithm a = (rep+i)%N_ALG;
            uint64_t begin = now_ns();
            p[a] = prepare(t, a);
            prep[a] = a == BELLMAN ? 0 : now_ns()-begin;
        }
        for (int qi = 0; qi < nq; ++qi) {
            Result results[N_ALG];
            uint64_t elapsed[N_ALG];
            Query q = queries[qi];
            for (int i = 0; i < N_ALG; ++i) {
                Algorithm a = (rep+qi+i)%N_ALG;
                uint64_t begin = now_ns();
                search(t, p[a], a, q, cap, &results[a]);
                elapsed[a] = now_ns()-begin;
            }
            for (Algorithm a = DFS; a < N_ALG; ++a) {
                Result r = results[a];
                if (!valid_path(t, q, &r) || (!r.capped && r.arrival != results[CSA].arrival)) {
                    fprintf(stderr, "Verification failure: query %d rep %d algorithm %s\n",qi,rep,names[a]);
                    return 1;
                }
                if (demo) {
                    printf("%-3s  arrival=%d  checks=%"PRIu64"  itinerary:",names[a],r.arrival,r.checks);
                    for (int k = 0; k < r.length; ++k) {
                        Ride e = rides[r.path[k]];
                        printf(" %d->%d [%02d:%02d-%02d:%02d]",e.from,e.to,e.dep/60,e.dep%60,e.arr/60,e.arr%60);
                    }
                    puts("");
                } else {
                    printf("%d,%d,%s,%"PRIu64",%"PRIu64",%"PRIu64",%d,%d,%"PRIu64",%"PRIu64",%"PRIu64",%"PRIu64",%"PRIu64"\n",
                        rep,qi,names[a],prep[a],p[a].sort_comparisons,elapsed[a],r.capped,r.arrival,
                        r.checks,r.calls,r.paths,r.passes,r.updates);
                }
            }
        }
        for (int a = 0; a < N_ALG; ++a) release(p[a]);
    }
    free(queries); free(rides);
    return 0;
}
