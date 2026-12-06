"""Deterministic synthetic schedules. Ride fields: from,to,departure,arrival,trip,mode."""
from itertools import combinations
from random import Random
from time import perf_counter_ns

SEEDS = (7, 17, 27)
STARTS = (480, 780, 1080)
SIZES = ((8, 40), (12, 80), (30, 500), (60, 2000), (120, 8000))


def pairs(v, seed):
    rng = Random(seed)
    selected = []
    while len(selected) < 10:
        a, b = rng.sample(range(v), 2)
        if (a, b) not in selected:
            selected.append((a, b))
    return selected


def queries(od):
    return [(a, b, start) for a, b in od for start in STARTS]


def mixed(v, count, seed):
    rng = Random(seed)
    rows = []
    def add(a, b, dep):
        rows.append((a, b, dep, dep+rng.randint(3, 19), len(rows), rng.randrange(2)))
    # A late direct service guarantees the ten query pairs are reachable.
    for a, b in pairs(v, seed):
        add(a, b, 1120 + rng.randrange(60))
    for a in range(v):
        if len(rows) < count:
            add(a, (a+1) % v, 480+rng.randrange(720))
    while len(rows) < count:
        a, b = rng.sample(range(v), 2)
        add(a, b, rng.randint(450, 1200))
    rng.shuffle(rows)
    return rows


def branch_network(width, seed):
    # Five forward stages. Padding lives in a disconnected two-stop component.
    rows = []
    for stage in range(5):
        for option in range(width):
            dep = 480+stage*12+option
            rows.append((stage, stage+1, dep, dep+4, len(rows), stage % 2))
    while len(rows) < 40:
        dep = 480 if len(rows) == 39 else 540
        rows.append((6, 7, dep, dep+4, len(rows), 1))
    Random(seed).shuffle(rows)
    return rows


def corridor(seed):
    rng = Random(seed)
    rows = []
    for time in STARTS:
        for direction in (1, -1):
            for i in range(11):
                a = i if direction == 1 else 11-i
                dep = time + i*12 + rng.randrange(3)
                rows.append((a, a+direction, dep, dep+5, len(rows), i % 2))
    return rows


def vehicles(seed, headway):
    rng = Random(seed)
    trips = []
    for line, stops in enumerate(((0,1,2,3), (3,4,5,6), (6,7,8,9), (9,10,11,0))):
        for route in (stops, stops[::-1]):
            phase = rng.randrange(4)
            for start in range(480+phase, 1181, headway):
                rows = []
                for i in range(3):
                    dep = start+i*6
                    rows.append((route[i], route[i+1], dep, dep+5, len(trips), line % 2))
                trips.append(rows)
    return trips


def direct(trips):
    rows = []
    for trip in trips:
        for i, end in combinations(range(len(trip)+1), 2):
            first, last = trip[i], trip[end-1]
            rows.append((first[0], last[1], first[2], last[3], first[4], first[5]))
    return rows


def scenarios(seed):
    for experiment, levels in (
        ("scale", SIZES),
        ("fixed_v", ((30, 80), (30, 500), (30, 2000))),
        ("fixed_m", ((12, 500), (30, 500), (60, 500))),
    ):
        for v, m in levels:
            yield experiment, f"{v}-{m}", v, mixed(v,m,seed), queries(pairs(v,seed)), 0
    for width in (1, 2, 3):
        yield "branch", str(width), 8, branch_network(width,seed), [(0,5,480)], 0
    base = corridor(seed)
    for order in ("ascending","shuffled","descending"):
        rows = sorted(base, key=lambda r: r[2], reverse=order=="descending")
        if order == "shuffled":
            Random(seed).shuffle(rows)
        yield "order", order, 12, rows, queries(pairs(12,seed)), 0
    rng = Random(seed+100)
    v = 12
    requests = [(*rng.sample(range(v),2),rng.choice(STARTS)) for _ in range(1000)]
    yield "repeat", "prefix", v, mixed(v,80,seed), requests, 0
    # Use reduced service windows for the through-ride ablation, to allow exhaustive DFS.
    trips = [trip for trip in vehicles(seed,30) if any(t <= trip[0][2] < t+30 for t in STARTS)]
    for model in ("adjacent","direct"):
        start = perf_counter_ns()
        rows = [row for trip in trips for row in trip] if model == "adjacent" else direct(trips)
        build_ns = perf_counter_ns() - start
        Random(seed).shuffle(rows)
        yield "through", model, 12, rows, queries(pairs(12,seed)), build_ns
    for gap in (5, 15, 30):
        rows = [row for trip in vehicles(seed,gap) for row in trip]
        Random(seed).shuffle(rows)
        yield "headway", str(gap), 12, rows, queries(pairs(12,seed)), 0
