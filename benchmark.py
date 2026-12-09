#!/usr/bin/env python3
"""Compare four subset-sum DP patterns in Python, C++, and Haskell."""

import argparse
import csv
import random
import shutil
import statistics
import subprocess
import time
from functools import cache, lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ALGORITHMS = ("TT", "BT", "TB", "BB")
LANGUAGES = ("Python", "C++", "Haskell")


def solve_tt(n, target, values):
    @cache
    def f(i, remaining):
        if remaining < 0:
            return False
        if remaining == 0:
            return True
        if i == 0:
            return False
        return f(i - 1, remaining - values[i - 1]) or f(i - 1, remaining)

    return f(n, target)


def solve_bt(n, target, values):
    reachable = {0}
    for value in values:
        new = {subtotal + value for subtotal in reachable if subtotal + value <= target}
        reachable |= new
        if target in reachable:
            return True
    return target in reachable


def solve_tb(n, target, values):
    @lru_cache(maxsize=None)
    def f(i):
        if i == 0:
            return (True,) + (False,) * target
        previous = f(i - 1)
        value = values[i - 1]
        current = list(previous)
        for subtotal in range(target, value - 1, -1):
            if previous[subtotal - value]:
                current[subtotal] = True
        return tuple(current)

    return f(n)[target]


def solve_bb(n, target, values):
    reachable = [False] * (target + 1)
    reachable[0] = True
    for value in values:
        for subtotal in range(target, value - 1, -1):
            if reachable[subtotal - value]:
                reachable[subtotal] = True
    return reachable[target]


SOLVERS = dict(zip(ALGORITHMS, (solve_tt, solve_bt, solve_tb, solve_bb)))


def compile_languages(languages, build_dir):
    commands = {}
    if "C++" in languages:
        if not shutil.which("g++"):
            raise RuntimeError("C++ requested, but g++ is not installed.")
        binary = build_dir / "subset_sum_cpp"
        subprocess.run(
            ["g++", "-O3", "-std=c++17", str(ROOT / "subset_sum.cpp"), "-o", str(binary)],
            check=True,
        )
        commands["C++"] = [str(binary)]
    if "Haskell" in languages:
        if not shutil.which("ghc"):
            raise RuntimeError("Haskell requested, but ghc is not installed.")
        subprocess.run(
            ["ghc", "-O2", "-outputdir", str(build_dir), "-o",
             str(build_dir / "subset_sum_haskell"), str(ROOT / "SubsetSum.hs")],
            check=True,
        )
        commands["Haskell"] = [str(build_dir / "subset_sum_haskell")]
    return commands


def make_input(target, repeats, samples, cases):
    lines = [f"{target} {repeats} {samples} {len(cases)}"]
    lines.extend(f"{n} {' '.join(map(str, values))}" for n, values in cases)
    return "\n".join(lines) + "\n"


def run_external(command, input_text, language):
    result = subprocess.run(
        command, input=input_text, text=True, capture_output=True
    )
    if result.returncode:
        raise RuntimeError(f"{language} benchmark failed:\n{result.stderr}")
    parsed = {}
    for line in result.stdout.splitlines():
        fields = line.split()
        if len(fields) != 5:
            raise RuntimeError(f"Unexpected {language} output: {line!r}")
        parsed[int(fields[0])] = dict(zip(ALGORITHMS, map(float, fields[1:])))
    return parsed


def run_python(target, repeats, samples, cases):
    cases_by_n = {}
    for n, values in cases:
        cases_by_n.setdefault(n, []).append(values)
        expected = SOLVERS["BB"](n, target, values)
        for name, solve in SOLVERS.items():
            if solve(n, target, values) != expected:
                raise AssertionError(f"Python {name} mismatch at N={n}")
    samples_by_n = {
        n: {name: [] for name in ALGORITHMS} for n in cases_by_n
    }
    for n, instances in cases_by_n.items():
        for sample in range(samples):
            for offset in range(len(ALGORITHMS)):
                name = ALGORITHMS[(sample + offset) % len(ALGORITHMS)]
                solve = SOLVERS[name]
                start = time.process_time()
                for _ in range(repeats):
                    for values in instances:
                        solve(n, target, values)
                elapsed = time.process_time() - start
                samples_by_n[n][name].append(
                    elapsed / (repeats * len(instances))
                )
    return {
        n: {name: statistics.median(times) for name, times in algorithms.items()}
        for n, algorithms in samples_by_n.items()
    }


def benchmark(args):
    selected_languages = [name for name in LANGUAGES if name in args.languages]
    random.seed(args.seed)
    cases = [
        (n, [random.randint(800, 8000) for _ in range(n)])
        for n in range(args.min_n, args.max_n + 1, args.step)
        for _ in range(args.instances)
    ]

    build_dir = ROOT / ".build"
    build_dir.mkdir(exist_ok=True)
    commands = compile_languages(selected_languages, build_dir)
    input_text = make_input(args.target, args.repeats, args.samples, cases)

    results = {}
    for language in selected_languages:
        if language == "Python":
            results[language] = run_python(
                args.target, args.repeats, args.samples, cases
            )
        else:
            results[language] = run_external(commands[language], input_text, language)
        print(f"Completed {language}")

    for language, rows in results.items():
        if set(rows) != {n for n, _ in cases}:
            raise RuntimeError(f"{language} did not return results for every N.")
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    write_results(output, results)
    plot_results(
        output, results, args.target, args.instances, args.repeats, args.samples
    )
    print(f"Saved results to {output} and {output.with_suffix('.png')}")


def write_results(path, results):
    ns = sorted(next(iter(results.values())))
    with path.open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["N", "Language", *ALGORITHMS])
        for n in ns:
            for language in results:
                writer.writerow(
                    [n, language, *(f"{results[language][n][a]:.9g}" for a in ALGORITHMS)]
                )


def plot_results(csv_path, results, target, instances, repeats, samples):
    import matplotlib.pyplot as plt

    ns = sorted(next(iter(results.values())))
    markers = dict(zip(ALGORITHMS, ("o", "s", "^", "D")))
    fig, ax = plt.subplots(figsize=(11, 7))
    for language, rows in results.items():
        for algorithm in ALGORITHMS:
            ax.plot(
                ns,
                [rows[n][algorithm] for n in ns],
                marker=markers[algorithm],
                label=f"{language} {algorithm}",
            )
    ax.set_xlabel("N (number of elements)")
    ax.set_ylabel("Median CPU time per solve (seconds)")
    ax.set_title(
        f"Subset Sum DP: Four Evaluation Patterns by Language\n"
        f"Target S={target}; {instances} instances, {repeats} repetitions, "
        f"median of {samples} batches"
    )
    ax.set_yscale("log")
    ax.grid(True, which="both", linestyle="--", alpha=0.6)
    ax.legend(ncol=3, fontsize=9)
    fig.tight_layout()
    fig.savefig(csv_path.with_suffix(".png"), dpi=160)
    plt.close(fig)

    plot_n100_bar(csv_path, results)


def plot_n100_bar(csv_path, results):
    import matplotlib.pyplot as plt

    n = max(next(iter(results.values())).keys())
    if n not in next(iter(results.values())):
        return

    languages = list(results)
    algorithms = ALGORITHMS
    x = range(len(languages))
    width = 0.18

    fig, ax = plt.subplots(figsize=(10, 6))
    for index, algorithm in enumerate(algorithms):
        offsets = [
            index - (len(algorithms) - 1) / 2
            for index in range(len(algorithms))
        ]
        values = [results[language][n][algorithm] for language in languages]
        ax.bar(
            [position + offsets[index] * width for position in x],
            values,
            width=width,
            label=algorithm,
        )

    ax.set_yscale("log")
    ax.set_xticks(list(x), languages)
    ax.set_xlabel("Language")
    ax.set_ylabel("Median CPU time per solve (seconds)")
    ax.set_title(
        f"Subset Sum DP at N={n}: Four Evaluation Patterns by Language"
    )
    ax.grid(True, axis="y", which="both", linestyle="--", alpha=0.6)
    ax.legend(ncol=4)
    fig.tight_layout()
    bar_path = csv_path.with_name(f"N{n}_comparison.png")
    fig.savefig(bar_path, dpi=160)
    plt.close(fig)


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--languages", nargs="+", choices=LANGUAGES, default=list(LANGUAGES))
    parser.add_argument("--target", type=int, default=20_000)
    parser.add_argument("--min-n", type=int, default=10)
    parser.add_argument("--max-n", type=int, default=100)
    parser.add_argument("--step", type=int, default=10)
    parser.add_argument("--instances", type=int, default=10)
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--samples", type=int, default=5)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path, default=Path("results/comparison.csv"))
    args = parser.parse_args()
    if args.target < 0 or args.min_n < 1 or args.max_n < args.min_n:
        parser.error("target must be non-negative and 1 <= min-n <= max-n")
    if args.step < 1 or args.instances < 1 or args.repeats < 1 or args.samples < 1:
        parser.error("step, instances, repeats, and samples must be positive")
    return args


if __name__ == "__main__":
    benchmark(parse_args())
