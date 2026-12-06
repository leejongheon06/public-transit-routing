"""Generate inputs, run C benchmark, preserve all observations and inputs."""
import csv
import gzip
import os
from pathlib import Path
import platform
import shlex
import subprocess
import time
from contextlib import ExitStack
from inputs import scenarios, SEEDS

OUT = Path("results")
RAW_HEADER = "rep,query,algorithm,prep_ns,sort_comparisons,query_ns,capped,arrival,checks,calls,paths,passes,updates"
REP = 50
CAP = 12000


def opened(stack, name, header):
    f = stack.enter_context(gzip.open(OUT/name, "wt", encoding="utf-8", compresslevel=5))
    writer = csv.writer(f, lineterminator="\n")
    writer.writerow(header.split(","))
    return writer


def run():
    OUT.mkdir(exist_ok=True)
    cc = shlex.split(os.environ.get("CC", "cc"))
    cpu = platform.processor() or platform.machine()
    if Path("/proc/cpuinfo").exists():
        cpu = next((line.split(":",1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                    if line.startswith("model name")), cpu)
    (OUT/"environment.txt").write_text(
        f"OS: {platform.platform()}\nCPU: {cpu}\nPython: {platform.python_version()}\n"
        f"Compiler: {subprocess.check_output(cc+['--version'],text=True).splitlines()[0]}\n"
        f"CFLAGS: {os.environ.get('CFLAGS', '-std=c17 -Wall -Wextra -O2')}\n"
        f"Clock: CLOCK_MONOTONIC (ns); reps={REP}; DFS check cap={CAP}; seeds={SEEDS}\n")
    with ExitStack() as stack:
        measurements = opened(stack,"measurements.csv.gz","experiment,level,seed,"+RAW_HEADER)
        inputs = opened(stack,"rides.csv.gz","experiment,level,seed,id,from,to,dep,arr,trip,mode")
        requests = opened(stack,"queries.csv.gz","experiment,level,seed,id,source,target,start")
        meta = csv.writer(stack.enter_context((OUT/"datasets.csv").open("w")),lineterminator="\n")
        meta.writerow("experiment,level,seed,V,M,Q,generator_ns,representation_ns".split(","))
        for seed in SEEDS:
            stream = iter(scenarios(seed))
            while True:
                start = time.perf_counter_ns()
                item = next(stream, None)
                if item is None:
                    break
                duration = time.perf_counter_ns()-start
                experiment,level,v,rows,queries,build = item
                key = (experiment,level,seed)
                meta.writerow((*key,v,len(rows),len(queries),duration,build))
                inputs.writerows((*key,i,*r) for i,r in enumerate(rows))
                requests.writerows((*key,i,*q) for i,q in enumerate(queries))
                payload = [(v,len(rows),len(queries),REP,CAP),*rows,*queries]
                data = "".join(" ".join(map(str,row))+"\n" for row in payload)
                trial = subprocess.run(["routing/bench.out"],input=data, capture_output=True,text=True)
                if trial.returncode:
                    raise RuntimeError(f"{key}: {trial.stderr}")
                lines = trial.stdout.splitlines()
                assert len(lines) == REP * len(queries) * 3
                measurements.writerows((*key,*line.split(",")) for line in lines)
                print(f"{experiment:9} {level:12} seed={seed:2} V={v:3} M={len(rows):5} queries={len(queries):4} verified",flush=True)


if __name__ == "__main__":
    run()
