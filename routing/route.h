#ifndef ROUTE_H
#define ROUTE_H

#include <stdint.h>
#define MAX_STOPS 256
#define TRANSFER 3
#define NO_ROUTE (-1)

typedef enum { DFS, BELLMAN, CSA, N_ALG } Algorithm;
typedef struct { int from, to, dep, arr, trip, mode; } Ride;
typedef struct { int source, target, start; } Query;
typedef struct { int stops, count; const Ride *rides; } Table;
typedef struct {
    int *index, *offset;
    uint64_t sort_comparisons;
} Prepared;
typedef struct {
    int arrival, length, path[MAX_STOPS], capped;
    uint64_t checks, calls, paths, passes, updates;
} Result;

Prepared prepare(Table t, Algorithm a);
void release(Prepared p);
void search(Table t, Prepared p, Algorithm a, Query q, uint64_t limit, Result *r);
int valid_path(Table t, Query q, const Result *r);
#endif
