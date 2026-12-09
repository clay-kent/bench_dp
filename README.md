# Subset Sum DP Benchmark

This repository compares four dynamic-programming evaluation patterns for the
subset-sum problem across Python, C++, and Haskell.

The benchmark uses sparse instances (`800`–`8000`) and a target sum of
`20,000`. This setup asks whether the two axes—iteration over elements `n`
and iteration over sums `s`—are more useful top-down or bottom-up.

![Subset-sum benchmark](results/comparison.png)

## Key result

At `N=100`, BT (bottom-up over `n`, sparse/top-down over the reachable sums)
is consistently the fastest pattern in the generated run:

| Language | TT (s) | BT (s) | TB (s) | BB (s) |
|---|---:|---:|---:|---:|
| Python | 0.023938 | **0.000595** | 0.074836 | 0.070592 |
| C++ | 0.001537 | **0.000419** | 0.003690 | 0.001549 |
| Haskell | 0.012977 | **0.000185** | 0.009109 | 0.004700 |

BT benefits from keeping only actually reachable sums. In contrast, TB and BB
process the full dense sum range. TT has memoization overhead and explores
both branches. The exact order and absolute timings can vary by machine,
input instance, and runtime.

![N=100 bar chart](results/N100_comparison.png)

## Evaluation patterns

| Pattern | Element-axis `n` | Sum-axis `s` | Implementation |
|---|---|---|---|
| **TT** | Top-down recursion | Memoized recursion | Memoized 2D search |
| **BT** | Bottom-up loop | Sparse/top-down set | Iterate elements; keep reachable sums in a set |
| **TB** | Top-down recursion | Bottom-up dense array | Build each dense sum table while descending `n` |
| **BB** | Bottom-up loop | Bottom-up dense array | Single in-place 1D sum table |

The implementations are in:

- [Python benchmark](benchmark.py)
- [C++ implementation](subset_sum.cpp)
- [Haskell implementation](SubsetSum.hs)

## Benchmark methodology

1. Generate deterministic pseudo-random positive values in the range
   `800`–`8000`.
2. Run the same instances and target sum in every language.
3. Check every timed implementation against BB for correctness.
4. Warm up the implementations through correctness checks.
5. Rotate algorithm order between batches.
6. Measure process CPU time rather than wall-clock time.
7. Report the median of five batches for every `(language, N, pattern)`.

The defaults are:

- Target `S=20,000`
- `N=10, 20, ..., 100`
- 10 instances per `N`
- 1 repetition per batch
- 5 batches
- Fixed random seed `42`

Timing excludes executable compilation and process startup, which keeps the
comparison focused on solver execution.

## Requirements

- Python 3
- `g++` with C++17 support
- GHC
- Matplotlib

Install Matplotlib for Python if it is not already available:

```sh
python3 -m pip install matplotlib
```

## Quick start

Run the complete three-language benchmark:

```sh
python3 benchmark.py
```

The command generates:

- `results/comparison.csv` — tabular timings
- `results/comparison.png` — timing curves for all patterns and languages
- `results/N100_comparison.png` — grouped bar chart for `N=100`

## Configuration

```sh
python3 benchmark.py --help
```

Common options:

| Option | Default | Description |
|---|---:|---|
| `--languages` | Python C++ Haskell | Languages to benchmark |
| `--target` | 20,000 | Subset sum target |
| `--min-n` | 10 | Smallest element count |
| `--max-n` | 100 | Largest element count |
| `--step` | 10 | Element-count interval |
| `--instances` | 10 | Random instances per `N` |
| `--repeats` | 1 | Solver repetitions inside each batch |
| `--samples` | 5 | Timed batches used for the median |
| `--seed` | 42 | Random seed |
| `--output` | `results/comparison.csv` | CSV output path |

Examples:

```sh
# Compare native implementations only
python3 benchmark.py --languages C++ Haskell

# Increase input and batch counts
python3 benchmark.py --instances 20 --repeats 2 --samples 7

# Use a smaller range for a quick smoke test
python3 benchmark.py --min-n 10 --max-n 30 --step 10 --instances 3 --samples 3
```

## Output format

`results/comparison.csv` has one row for each language and element count:

```text
N,Language,TT,BT,TB,BB
100,Python,0.0239378692,0.0005954196,0.0748355205,0.0705918445
100,C++,0.0015373,0.0004185,0.00369,0.0015493
100,Haskell,0.0129770631,0.0001854379,0.0091091145,0.0046996863
```

Values are median CPU seconds per solve in the most recent run.

## Interpretation and caveats

- This is an empirical benchmark, not an asymptotic complexity claim.
- BT is favorable here because the values are large relative to the target and
  many partial sums remain unreachable.
- Dense-sum patterns may compare differently for dense instances or a much
  larger target.
- TT is not directly comparable to the bottom-up patterns in terms of
  implementation cost; recursion, memoization, and language runtime behavior
  all contribute.
- Shared hosting and CPU frequency changes can affect small absolute timings.
  Compare median values over enough instances and rerun the benchmark several
  times before drawing strong conclusions.

## License

MIT License. See [LICENSE](LICENSE).
