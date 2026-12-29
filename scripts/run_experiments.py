"""Run E7, E8, E10, E11, E12, E14 (q1ga) and E1R, E16 (q2ga).

One job is one experiment on one instance. Finished variants are skipped, so the script can be
stopped and restarted.
"""

import argparse
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INPUTS = os.path.join(ROOT, "inputs")
EXT = ".exe" if os.name == "nt" else ""

C3 = "C_swap,C_ins,C_2opt"
C4 = "C_swap,C_2opt,C_rev,C_ins"
ALL4 = "EM_swap,C_swap,EM_2opt,C_2opt,EM_rev,C_rev,EM_ins,C_ins"
KMEANS = ["--init", "kmeans", "--kspec"]
KNN = ["--partner", "knn", "--knn", "10"]

# experiment -> (program, options)
EXPERIMENTS = {
    "E7_budget_2n": ("q1ga", ["--gk", "2", "--variants", C3]),
    "E7_budget_7n": ("q1ga", ["--gk", "7", "--variants", C3]),
    "E8_nn_start": ("q1ga", ["--init", "nn", "--variants", C4]),
    "E10_clustered_10": ("q1ga", KMEANS + ["10", "--variants", C3]),
    "E10_clustered_sqrt": ("q1ga", KMEANS + ["sqrt", "--variants", C3]),
    "E10_clustered_n30": ("q1ga", KMEANS + ["n30", "--variants", C3]),
    "E10_clustered_n10": ("q1ga", KMEANS + ["n10", "--variants", C3]),
    "E10_clustered_10_fileorder": ("q1ga", KMEANS + ["10", "--fileorder", "1", "--variants", C3]),
    "E11_clustered_em": ("q1ga", KMEANS + ["sqrt", "--variants", "EM_swap,EM_ins,EM_2opt"]),
    "E12_ox_tournament": ("q1ga", ["--xover", "ox", "--sel", "tour", "--variants", ALL4]),
    "E14_knn_partner_2000": ("q1ga", KNN + ["--variants", C3]),
    "E14_knn_partner_2n": ("q1ga", KNN + ["--gk", "2", "--variants", C3]),
    "E1R_euc": ("q2ga", ["--dist", "euc", "--variants", ALL4 + ",EM_oropt,C_oropt"]),
    "E16_man_random": ("q2ga", ["--dist", "man", "--variants", C3 + ",C_oropt,T_2opt,T_ins"]),
}


def size(inst):
    with open(os.path.join(INPUTS, inst + ".tsp")) as f:
        return sum(len(line.split()) == 3 and line.split()[0].isdigit() for line in f)


def run(exp, inst, out, n_runs):
    program, options = EXPERIMENTS[exp]
    folder = os.path.join(out, exp, inst)
    os.makedirs(folder, exist_ok=True)
    cmd = [os.path.join(ROOT, program + EXT), "--dir", INPUTS, "--out", folder]
    cmd += ["--inst", inst, "--runs", str(n_runs)] + options
    t0 = time.time()
    r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    return exp, inst, r.returncode, r.stderr.strip()[:200], time.time() - t0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--only", default="", help="comma-separated prefixes, e.g. E12,E1R")
    ap.add_argument("--inst", default="", help="comma-separated instance names")
    ap.add_argument("--runs", type=int, default=30)
    ap.add_argument("--out", default=os.path.join(ROOT, "data"), help="output folder")
    ap.add_argument("--list", action="store_true", help="only list the jobs")
    a = ap.parse_args()

    names = sorted((f[:-4] for f in os.listdir(INPUTS) if f.endswith(".tsp")), key=size)
    if a.inst:
        names = [i for i in names if i in a.inst.split(",")]
    exps = [e for e in EXPERIMENTS if not a.only or e.startswith(tuple(a.only.split(",")))]
    jobs = [(e, i) for e in exps for i in reversed(names)]
    if a.list:
        for e, i in jobs:
            print(f"{e:28s} {i}")
        return
    for program in {EXPERIMENTS[e][0] for e in exps}:
        if not os.path.exists(os.path.join(ROOT, program + EXT)):
            sys.exit(f"Compile first: g++ -O2 -std=c++17 src/{program}.cpp -o {program}")

    failed = 0
    with ThreadPoolExecutor(a.workers) as ex:
        futures = [ex.submit(run, e, i, a.out, a.runs) for e, i in jobs]
        for k, f in enumerate(as_completed(futures), 1):
            e, i, rc, err, sec = f.result()
            failed += rc != 0
            status = "ok" if rc == 0 else f"FAILED ({rc}) {err}"
            print(f"[{k}/{len(jobs)}] {e:28s} {i:10s} {status} {sec / 60:.1f} min", flush=True)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
