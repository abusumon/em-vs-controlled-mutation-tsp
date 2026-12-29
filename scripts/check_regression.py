"""Compare the runs in folder A with the same files in folder B (tour length and convergence
generation of every run).

    python scripts/check_regression.py check data

A may hold fewer instances, variants or runs than B. File names may carry a time stamp.
"""

import csv
import glob
import os
import re
import sys


def runs(path):
    with open(path) as f:
        return [(float(r["Best"]), r["ConvGen"]) for r in csv.DictReader(f)]


def index(folder):
    files = glob.glob(os.path.join(folder, "**", "*_runs*.csv"), recursive=True)
    return {re.sub(r"_runs.*", "", os.path.relpath(f, folder)): f for f in files}


def main():
    a, b = index(sys.argv[1]), index(sys.argv[2])
    bad = compared = 0
    for key, path in sorted(a.items()):
        x, y = runs(path), runs(b[key]) if key in b else []
        same = len(x) > 0 and x == y[: len(x)]
        compared += len(x)
        if not same:
            bad += 1
            print("DIFFERENT" if key in b else "MISSING", key)
    ok = len(a) > 0 and bad == 0
    print(f"{len(a)} files, {compared} runs compared, {bad} differ ->", "PASS" if ok else "FAIL")
    sys.exit(not ok)


if __name__ == "__main__":
    main()
