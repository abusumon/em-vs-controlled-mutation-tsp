# Controlled local search versus essential mutation in a genetic algorithm for the TSP

Programs, raw results, analysis scripts and report of the undergraduate project

> **Enhancing Genetic Algorithm Performance for the Travelling Salesman Problem: Controlled Local Search versus Essential Mutation**
> Md. Abu Bakkar Siddik Sumon, supervised by Dr. Md. Azizur Rahman
> Mathematics Discipline, Khulna University, Bangladesh, December 2026

The report is in [`report/Project_Report.pdf`](report/Project_Report.pdf).

A genetic algorithm (GA) can decide in different ways whether to keep a mutation. **Essential mutation (EM)** keeps a move only if it removes no edge that is common in good tours. **Controlled local search** keeps a move only if it shortens the tour. The project compares the two rules inside the same GA on 30 symmetric TSPLIB instances with 51 to 1432 cities.

| Question | Result |
|:--|:--|
| Is controlled mutation better than essential mutation? | It wins 111 of 120 comparisons, ties 9 and loses none. It stays ahead with longer budgets, clustered starts, rounded distances, and order crossover with tournament selection (three losses in 120 comparisons there). |
| Does each controlled move have its own range of instance sizes? | At 2000 generations, yes: 2-opt or reversion up to about 150 cities, insertion from about 200 to 440, swap from about 490, with three exceptions. The ranges move with the budget, the starting tours, the partner rule and the GA. |

## Contents

```
src/        C++ programs
  em_vs_c.cpp         EM and controlled mutation                      E1, E4
  em_vs_c_cem.cpp     controlled essential mutation (CEM)             E1, E5
  em_vs_c_diag.cpp    the same GA with checkpoints                    E3
  q1ga.cpp            GA with the options of the later experiments    E7, E8, E10, E11, E12, E14
  q2ga.cpp            q1ga plus or-opt, rounded and Manhattan distances    E1R, E16
tests/      check of the move gains
scripts/    experiment runner and regression check
analysis/   tables, figures and an independent check
inputs/     30 TSPLIB instances
data/       raw results, one folder per experiment
results/    tables (CSV)
figures/    figures (PNG)
report/     LaTeX source and PDF
```

## Experiments

All runs use an essential rate of 0.1, a mutation rate of 0.005 (0.05 in E5) and the seed `1 + r` for run `r`.

| Exp. | Folder in `data/` | Instances | Runs | Population / elite | What is tested |
|:--|:--|:--|--:|:--|:--|
| E1 | `E1_benchmark`, `CEM` | 30 | 30 | 300 / 60 | 4 moves with EM and controlled mutation, and CEM; 2000 generations |
| E3 | `E3_long_budget` | d493, u574 | 20 | 200 / 50 | 10,000 generations |
| E4 | `E4_large_population` | d493, u574 | 50 | 500 / 100 | 20,000 generations |
| E5 | `E5_CEM_high_rate` | 30 | 30 | 200 / 50 | CEM with mutation rate 0.05 |
| E7 | `E7_budget_2n`, `E7_budget_7n` | 30 | 30 | 300 / 60 | 2n and 7n generations |
| E8 | `E8_nn_start` | 30 | 30 | 300 / 60 | nearest-neighbour starting tours |
| E10 | `E10_clustered_*` | 30 | 30 | 300 / 60 | k-means starting tours, k = 10, √n, n/30, n/10; file order |
| E11 | `E11_clustered_em` | 30 | 30 | 300 / 60 | EM from k-means starting tours, k = √n |
| E12 | `E12_ox_tournament` | 30 | 30 | 300 / 60 | order crossover and tournament selection |
| E14 | `E14_knn_partner_2n`, `E14_knn_partner_2000` | 30 | 30 | 300 / 60 | partner drawn from the 10 nearest cities |
| E1R | `E1R_euc` | 30 | 30 | 300 / 60 | rounded Euclidean distances, 5 moves with EM and controlled mutation |
| E16 | `E16_man_random` | 30 | 30 | 300 / 60 | Manhattan distances, 4 controlled moves; 2-opt and insertion that also accept ties |

The numbering follows the report. `data/` holds the variants that the report uses.

Variant names: `EM_`, `C_` (controlled) or `T_` (controlled, also accepts moves with zero gain) followed by the move: `swap`, `2opt`, `rev` (reversion), `ins` (insertion), `oropt`.

## Rebuild the tables and figures

Needs Python 3.9 or newer. This takes about a minute and does not rerun the GA.

```bash
pip install -r requirements.txt
python analysis/tables_baseline.py      # E1, E3, E4, E5
python analysis/tables_settings.py      # all other experiments
python analysis/figures.py
python analysis/verify_extensions.py    # recomputes the E1R and E16 statistics independently
```

| In the report | File |
|:--|:--|
| Controlled vs EM (E1) | `results/E1_controlled_vs_EM.csv` |
| Controlled vs EM in all settings | `results/controlled_vs_EM_all_settings.csv`, `results/E3_E4_controlled_vs_EM.csv` |
| CEM by size | `results/E1_CEM_by_size.csv`, `results/E1_CEM_tests.csv` |
| Winning move by size | `results/E1_winner_by_size.csv` |
| Winning moves in other settings | `results/winners_all_settings.csv`, `results/winner_counts.csv` |
| Mean lengths, run time, a280 | `results/E1_mean_lengths.csv`, `results/E1_run_time.csv`, `results/E1_a280.csv` |
| Acceptance and gain (E3) | `results/E3_move_statistics.csv` |
| Gap to best-known tours | `results/E1_gap_to_best_known.csv`, `results/E3_E4_controlled_vs_EM.csv` |
| Rounded distances (E1R), or-opt vs 2-opt | `results/E1R_median_gap.csv`, `results/E1R_oropt_vs_2opt.csv` |
| Manhattan vs rounded Euclidean winners | `results/E16_vs_E1R_winners.csv` |

## Run the experiments

Needs a C++17 compiler (g++). No libraries.

```bash
g++ -O2 -std=c++17 -static src/q1ga.cpp -o q1ga
g++ -O2 -std=c++17 -static src/q2ga.cpp -o q2ga
g++ -O2 -std=c++17 -static tests/test_q2ga.cpp -o test_q2ga && ./test_q2ga
```

On Windows, `-static` avoids errors about a missing or wrong `libstdc++` DLL.

A short check that the programs reproduce the stored results (a few minutes):

```bash
python scripts/run_experiments.py --inst eil51 --runs 4 --out check
python scripts/check_regression.py check data
```

The full experiments with `q1ga` and `q2ga` take days of processor time on a laptop. They write to `data/` and skip variants that already have results, so use `--out` for a fresh run:

```bash
python scripts/run_experiments.py --list
python scripts/run_experiments.py --only E12,E14 --out new_data
```

E1, E3, E4 and E5 use the `em_vs_c*` programs. They read all of `inputs/` and write to `output/`. Their settings are constants at the top of each file, and the files ship with the settings of E1, CEM (E1) and E3. For the others, change:

| Exp. | Program | `POP_SIZE` | `ELITE_SIZE` | `GENERATIONS` | `MUT_RATE` | `N_RUNS` | `INST_ONLY` |
|:--|:--|--:|--:|--:|--:|--:|:--|
| E4 | `em_vs_c.cpp` | 500 | 100 | 20000 | 0.005 | 50 | `{"d493", "u574"}` |
| E5 | `em_vs_c_cem.cpp` | 200 | 50 | 2000 | 0.05 | 30 | `{}` |

## Data files

- `*_runs*.csv`: one row per run, in run order. `Best` is the final tour length and `ConvGen` the generation in which it was found. The time is in seconds; compare times only within E1, because some later runs were interrupted.
- `*_FR*.csv`: best length in each generation of run 1.
- `ALL_*_summary_*.csv`, `SUMMARY.csv`: one row per variant.
- `DIAG*.csv`: tour length, attempted and accepted moves, and total gain at checkpoints. E1R and E16 have no `DIAG.csv`, because parallel jobs wrote to the same file and damaged it. No result depends on it.
- `Switch1`, `Switch2` and `Unique` are unused.

## Licence

The code and results are under the MIT licence (see `LICENSE`). The instances come from [TSPLIB](http://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/) (Reinelt, 1991).
