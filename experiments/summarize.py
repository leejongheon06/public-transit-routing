"""Pool raw observations by condition; preserve matched pairs and query-prefix totals."""
import csv
import gzip
from collections import defaultdict
from pathlib import Path
from statistics import median

OUT = Path("results")
PREFIXES = (1, 10, 100, 1000)


def save(name, rows):
    with (OUT/name).open("w") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def summarize():
    groups = defaultdict(lambda: defaultdict(list))
    batches = defaultdict(lambda: defaultdict(list))
    through = {}
    prefix_times = defaultdict(list)
    with gzip.open(OUT/"measurements.csv.gz","rt") as f:
        for row in csv.DictReader(f):
            exp, level, alg = row["experiment"], row["level"], row["algorithm"]
            seed, rep, qi = (int(row[k]) for k in ("seed","rep","query"))
            g = groups[exp,level,alg]
            elapsed = int(row["query_ns"])
            g["ns"].append(elapsed)
            if qi == 0:
                g["prep_ns"].append(int(row["prep_ns"]))
                g["sort_comparisons"].append(int(row["sort_comparisons"]))
            if rep == 0:
                for field in ("capped", "checks","calls","paths","passes","updates","arrival"):
                    g[field].append(int(row[field]))
                if exp == "through" and alg == "CSA":
                    through[seed,qi,level] = int(row["arrival"])
            if exp == "repeat":
                key = seed, rep, alg
                if qi == 0:
                    prefix_times[key] = []
                sample = prefix_times[key]
                sample.append(elapsed)
                if qi+1 in PREFIXES:
                    b = batches[qi+1,alg]
                    total = sum(sample)
                    b["total_ns"].append(total+int(row["prep_ns"]))
                    b["mean_query_ns"].append(total/(qi+1))
                    b["median_query_ns"].append(median(sample))
    rows = []
    for (exp,level,alg), g in groups.items():
        n = len(g["capped"])
        rows.append(dict(experiment=exp,level=level,algorithm=alg,queries=n,
                         completed=n-sum(g["capped"]),timed_runs=len(g["ns"]),
                         median_ns=median(g["ns"]),min_ns=min(g["ns"]),max_ns=max(g["ns"]),
                         median_prep_ns=median(g["prep_ns"]),
                         median_sort_comparisons=median(g["sort_comparisons"]),
                         **{"median_"+k:median(g[k]) for k in ("checks","calls","paths","passes","updates")}))
    save("summary.csv",rows)
    save("repeated.csv",[
        dict(Q=q,algorithm=alg,batches=len(vals["total_ns"]),
             **{"median_"+k:median(v) for k,v in vals.items()},
             min_total_ns=min(vals["total_ns"]),max_total_ns=max(vals["total_ns"]))
        for (q,alg),vals in batches.items()])
    paired = []
    for seed,qi,level in sorted(through):
        if level != "adjacent":
            continue
        before,after = through[seed,qi,level],through[seed,qi,"direct"]
        if before >= 0:
            assert 0 <= after <= before
        status = ("new" if after >= 0 else "unreachable") if before < 0 else (
            "earlier" if after < before else "same")
        paired.append(dict(seed=seed,query=qi,adjacent_arrival=before,direct_arrival=after,
                           change=status,minutes_saved=before-after if status in ("same","earlier") else ""))
    save("through_pairs.csv",paired)


if __name__ == "__main__":
    summarize()
