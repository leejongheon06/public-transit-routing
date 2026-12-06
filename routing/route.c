#include "route.h"
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int *integers(int count) {
    int *p = calloc(count ? count : 1, sizeof *p);
    if (!p) { perror("calloc"); exit(EXIT_FAILURE); }
    return p;
}

/* Stable merge sort of ride indices. Ties retain their original order. */
static void sort_by_departure(Table t, Prepared *p, int *tmp, int lo, int hi) {
    if (hi - lo < 2) return;
    int mid = lo + (hi - lo) / 2;
    sort_by_departure(t, p, tmp, lo, mid);
    sort_by_departure(t, p, tmp, mid, hi);
    int i = lo, j = mid;
    for (int k = lo; k < hi; ++k) {
        int left = j == hi;
        if (i < mid && j < hi) {
            p->sort_comparisons++;
            left = t.rides[p->index[i]].dep <= t.rides[p->index[j]].dep;
        }
        tmp[k] = left ? p->index[i++] : p->index[j++];
    }
    memcpy(p->index + lo, tmp + lo, (hi-lo) * sizeof *tmp);
}

Prepared prepare(Table t, Algorithm a) {
    Prepared p = {0};
    if (a == BELLMAN) return p;
    p.index = integers(t.count);
    if (a == CSA) {
        for (int i = 0; i < t.count; ++i) p.index[i] = i;
        int *tmp = integers(t.count);
        sort_by_departure(t, &p, tmp, 0, t.count);
        free(tmp);
    } else {
        p.offset = integers(t.stops + 1);
        for (int i = 0; i < t.count; ++i) p.offset[t.rides[i].from+1]++;
        int cursor[MAX_STOPS];
        for (int s = 0; s < t.stops; ++s) {
            p.offset[s+1] += p.offset[s];
            cursor[s] = p.offset[s];
        }
        for (int i = 0; i < t.count; ++i) p.index[cursor[t.rides[i].from]++] = i;
    }
    return p;
}

void release(Prepared p) { free(p.index); free(p.offset); }

typedef struct {
    Table t;
    Prepared p;
    Query q;
    uint64_t limit;
    Result *r;
    int path[MAX_STOPS];
    unsigned char visited[MAX_STOPS];
} Walk;

static void enumerate(Walk *w, int stop, int time, int depth) {
    Result *r = w->r;
    r->calls++;
    if (stop == w->q.target) {
        r->paths++;
        if (r->arrival == NO_ROUTE || time < r->arrival) {
            r->arrival = time;
            r->length = depth;
            memcpy(r->path, w->path, depth * sizeof(int));
            r->updates++;
        }
        return;
    }
    w->visited[stop] = 1;
    for (int k = w->p.offset[stop]; k < w->p.offset[stop+1]; ++k) {
        if (r->checks >= w->limit) { r->capped = 1; break; }
        int id = w->p.index[k];
        Ride e = w->t.rides[id];
        r->checks++;
        if (!w->visited[e.to] && e.dep >= time + (depth ? TRANSFER : 0)) {
            w->path[depth] = id;
            enumerate(w, e.to, e.arr, depth+1);
            if (r->capped) break;
        }
    }
    w->visited[stop] = 0;
}

void search(Table t, Prepared p, Algorithm a, Query q, uint64_t limit, Result *r) {
    *r = (Result){.arrival = NO_ROUTE};
    if (a == DFS) {
        Walk w = {.t=t, .p=p, .q=q, .limit=limit, .r=r};
        enumerate(&w, q.source, q.start, 0);
        return;
    }
    if (q.source == q.target) { r->arrival = q.start; return; }
    int best[MAX_STOPS], parent[MAX_STOPS];
    for (int i = 0; i < t.stops; ++i) { best[i] = INT_MAX; parent[i] = -1; }
    best[q.source] = q.start;
    int rounds = a == CSA ? 1 : t.stops-1;
    for (int pass = 0; pass < rounds; ++pass) {
        uint64_t before = r->updates;
        r->passes++;
        for (int k = 0; k < t.count; ++k) {
            int id = a == CSA ? p.index[k] : k;
            Ride e = t.rides[id];
            r->checks++;
            if (best[e.from] == INT_MAX) continue;
            int ready = best[e.from] + (e.from == q.source ? 0 : TRANSFER);
            if (ready <= e.dep && e.arr < best[e.to]) {
                best[e.to] = e.arr; parent[e.to] = id; r->updates++;
            }
        }
        if (before == r->updates) break;
    }
    if (best[q.target] == INT_MAX) return;
    r->arrival = best[q.target];
    for (int s = q.target; s != q.source; s = t.rides[parent[s]].from)
        r->path[r->length++] = parent[s];
    for (int i = 0; i < r->length/2; ++i) {
        int j = r->length-1-i, temp = r->path[i];
        r->path[i] = r->path[j]; r->path[j] = temp;
    }
}

int valid_path(Table t, Query q, const Result *r) {
    if (r->arrival == NO_ROUTE) return r->length == 0;
    if (r->length < 0 || r->length >= t.stops) return 0;
    int stop = q.source, time = q.start;
    for (int i = 0; i < r->length; ++i) {
        int id = r->path[i];
        if (id < 0 || id >= t.count) return 0;
        Ride e = t.rides[id];
        if (stop != e.from || e.dep < time + (i ? TRANSFER : 0) || e.arr <= e.dep) return 0;
        stop = e.to; time = e.arr;
    }
    return stop == q.target && time == r->arrival;
}
