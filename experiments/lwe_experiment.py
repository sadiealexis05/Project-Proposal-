#!/usr/bin/env python3
"""
LWE error-vector experiment harness.

Everything is held constant (matrix A, secret s, encryption randomness r,
message bits, modulus, dimensions) EXCEPT the error vector e, which is drawn
from a different distribution in each of the 10 tests.

Plain-LWE test (Regev-style bit encryption built on your lwe.py):
    keygen : b = A*s + e              (calculate_lwe)
    encrypt: u = A^T * r,  v = <b,r> + bit*floor(q/2)
    decrypt: d = v - <s,u>;  bit = 1 if d is closer to q/2 than to 0
Decryption noise is <e, r>, so it grows with the error size and the tails of
the distribution decide how often decryption fails.

Module-LWE test (optional, --module): times calculate_module_lwe and checks
that the injected error is recovered exactly from b - A*s.

Run from your project root (the folder that contains src/):
    python lwe_experiment.py
    python lwe_experiment.py --trials 20000 --n 64 --m 128
    python lwe_experiment.py --module --module-trials 20
"""

import argparse
import csv
import gc
import itertools
import math
import os
import random
import statistics
import time
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from src.lwe import (
        matrix_vector_multiply,
        calculate_lwe,
        calculate_module_lwe,
        module_matrix_vector_multiply,
    )
except ImportError:  # lwe.py sitting next to this script
    from lwe import (
        matrix_vector_multiply,
        calculate_lwe,
        calculate_module_lwe,
        module_matrix_vector_multiply,
    )

# ----------------------------------------------------------------------------
# Fixed experiment settings (identical for every test)
# ----------------------------------------------------------------------------
Q = 3329                 # matches the default modulus in lwe.py
FIXED_SEED = 12345       # seeds A, s, r, and the message bits
ERROR_SEED = 987654321   # seeds ONLY the error sampler


# ----------------------------------------------------------------------------
# Error samplers. Each takes (rng, length) and returns a list of ints.
# Gaussian and Laplace use exact table-based sampling (tails cut at 12 sigma /
# 20 scale units), so their cost is realistic and comparable.
# ----------------------------------------------------------------------------
def zero_sampler():
    return lambda rng, length: [0] * length


def cbd_sampler(eta):
    mask = (1 << eta) - 1

    def sample(rng, length):
        out = []
        for _ in range(length):
            x = rng.getrandbits(2 * eta)
            out.append(bin(x & mask).count("1") - bin(x >> eta).count("1"))
        return out

    return sample


def _table_sampler(weight_fn, cutoff):
    values = list(range(-cutoff, cutoff + 1))
    cum = list(itertools.accumulate(weight_fn(v) for v in values))

    def sample(rng, length):
        return rng.choices(values, cum_weights=cum, k=length)

    return sample


def gaussian_sampler(sigma):
    cutoff = math.ceil(12 * sigma)
    return _table_sampler(lambda v: math.exp(-(v * v) / (2 * sigma * sigma)), cutoff)


def uniform_sampler(a):
    return lambda rng, length: [rng.randint(-a, a) for _ in range(length)]


def laplace_sampler(b):
    cutoff = math.ceil(20 * b)
    return _table_sampler(lambda v: math.exp(-abs(v) / b), cutoff)


# (name, description, nominal sigma, sampler)
TESTS = [
    ("T1_zero",      "e = 0 (control)",            0.0,   zero_sampler()),
    ("T2_cbd2",      "centered binomial eta=2",    1.0,   cbd_sampler(2)),
    ("T3_gauss3.2",  "discrete Gaussian",          3.2,   gaussian_sampler(3.2)),
    ("T4_gauss10",   "discrete Gaussian",          10.0,  gaussian_sampler(10)),
    ("T5_gauss25",   "discrete Gaussian",          25.0,  gaussian_sampler(25)),
    ("T6_gauss50",   "discrete Gaussian (anchor)", 50.0,  gaussian_sampler(50)),
    ("T7_gauss75",   "discrete Gaussian",          75.0,  gaussian_sampler(75)),
    ("T8_gauss100",  "discrete Gaussian",          100.0, gaussian_sampler(100)),
    ("T9_uniform",   "uniform [-86,86], sigma~50", 50.0,  uniform_sampler(86)),
    ("T10_laplace",  "discrete Laplace b=35.4",    50.0,  laplace_sampler(35.36)),
]


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------
def centered(x, q=Q):
    """Map x mod q into (-q/2, q/2]."""
    x %= q
    return x - q if x > q // 2 else x


def wilson_interval(failures, trials, z=1.96):
    if trials == 0:
        return (0.0, 0.0)
    p = failures / trials
    denom = 1 + z * z / trials
    centre = (p + z * z / (2 * trials)) / denom
    half = z * math.sqrt(p * (1 - p) / trials + z * z / (4 * trials * trials)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def median_iqr(values_ns):
    """Return (median, IQR) in microseconds."""
    us = [v / 1000.0 for v in values_ns]
    med = statistics.median(us)
    if len(us) >= 4:
        q = statistics.quantiles(us, n=4)
        return med, q[2] - q[0]
    return med, 0.0


def pin_cpu():
    try:
        sched_setaffinity = getattr(os, "sched_setaffinity", None)
        if sched_setaffinity is not None:
            sched_setaffinity(0, {0})
    except OSError:
        pass  # not supported or not permitted on this OS


# ----------------------------------------------------------------------------
# Plain LWE experiment
# ----------------------------------------------------------------------------
def build_fixed_inputs(n, m, trials):
    rng = random.Random(FIXED_SEED)
    A = [[rng.randrange(Q) for _ in range(n)] for _ in range(m)]
    s = [rng.randrange(Q) for _ in range(n)]
    r = [rng.randrange(2) for _ in range(m)]
    messages = [rng.randrange(2) for _ in range(trials)]
    A_T = [list(col) for col in zip(*A)]  # transposed once, outside timing
    return A, A_T, s, r, messages


def run_trial(A, A_T, s, r, bit, sampler, err_rng, m, timed=True):
    clock = time.perf_counter_ns

    t0 = clock()
    e = sampler(err_rng, m)
    t1 = clock()
    b = calculate_lwe(A, s, e, Q)                       # keygen
    t2 = clock()
    u = matrix_vector_multiply(A_T, r, Q)               # encrypt
    v = (matrix_vector_multiply([b], r, Q)[0] + bit * (Q // 2)) % Q
    t3 = clock()
    su = matrix_vector_multiply([s], u, Q)[0]           # decrypt
    d = (v - su) % Q
    decoded = 1 if min(d, Q - d) > Q / 4 else 0
    t4 = clock()

    noise = centered(d - bit * (Q // 2))
    return decoded, noise, e, (t1 - t0, t2 - t1, t3 - t2, t4 - t3)


def run_plain_test(name, desc, nominal_sigma, sampler, fixed, n, m, trials, warmup):
    A, A_T, s, r, messages = fixed

    # Warm-up (separate RNG so it doesn't consume the real error stream)
    warm_rng = random.Random(0)
    for i in range(warmup):
        run_trial(A, A_T, s, r, messages[i % len(messages)], sampler, warm_rng, m)

    err_rng = random.Random(ERROR_SEED)  # identical seed in every test
    failures = 0
    noises = []
    e_sum = e_sq = e_count = 0
    t_sample, t_keygen, t_enc, t_dec = [], [], [], []

    gc.collect()
    gc.disable()
    try:
        for i in range(trials):
            decoded, noise, e, (ts, tk, te, td) = run_trial(
                A, A_T, s, r, messages[i], sampler, err_rng, m
            )
            if decoded != messages[i]:
                failures += 1
            noises.append(abs(noise))
            e_sum += sum(e)
            e_sq += sum(x * x for x in e)
            e_count += len(e)
            t_sample.append(ts)
            t_keygen.append(tk)
            t_enc.append(te)
            t_dec.append(td)
    finally:
        gc.enable()

    mean_e = e_sum / e_count
    emp_sigma = math.sqrt(max(0.0, e_sq / e_count - mean_e * mean_e))
    lo, hi = wilson_interval(failures, trials)
    row = {
        "test": name,
        "distribution": desc,
        "nominal_sigma": nominal_sigma,
        "empirical_sigma": round(emp_sigma, 3),
        "trials": trials,
        "failures": failures,
        "failure_rate": failures / trials,
        "ci95_low": lo,
        "ci95_high": hi,
        "noise_mean_abs": round(statistics.mean(noises), 2),
        "noise_max_abs": max(noises),
        "noise_threshold_q_over_4": Q // 4,
    }
    for label, data in (("sample", t_sample), ("keygen", t_keygen),
                        ("encrypt", t_enc), ("decrypt", t_dec)):
        med, iqr = median_iqr(data)
        row[f"{label}_median_us"] = round(med, 2)
        row[f"{label}_iqr_us"] = round(iqr, 2)
    return row


# ----------------------------------------------------------------------------
# Module-LWE experiment (optional)
# ----------------------------------------------------------------------------
def run_module_test(name, desc, nominal_sigma, sampler, k, degree, trials):
    rng = random.Random(FIXED_SEED)
    A = [[[rng.randrange(Q) for _ in range(degree)] for _ in range(k)] for _ in range(k)]
    s = [[rng.randrange(Q) for _ in range(degree)] for _ in range(k)]
    zero_err = [[0] * degree for _ in range(k)]
    # A*s is constant, so compute it once for the recovery check
    As = module_matrix_vector_multiply(A, s, Q, degree)

    err_rng = random.Random(ERROR_SEED)
    mismatches = 0
    max_abs = 0
    t_sample, t_calc = [], []
    clock = time.perf_counter_ns

    gc.collect()
    gc.disable()
    try:
        for _ in range(trials):
            t0 = clock()
            e = [sampler(err_rng, degree) for _ in range(k)]
            t1 = clock()
            b = calculate_module_lwe(A, s, e, Q, degree)
            t2 = clock()
            t_sample.append(t1 - t0)
            t_calc.append(t2 - t1)

            for row_b, row_as, row_e in zip(b, As, e):
                for cb, ca, ce in zip(row_b, row_as, row_e):
                    rec = centered(cb - ca)
                    max_abs = max(max_abs, abs(rec))
                    if rec != centered(ce):
                        mismatches += 1
    finally:
        gc.enable()

    row = {
        "test": name,
        "distribution": desc,
        "nominal_sigma": nominal_sigma,
        "trials": trials,
        "recovery_mismatches": mismatches,
        "noise_max_abs": max_abs,
        "noise_threshold_q_over_4": Q // 4,
    }
    for label, data in (("sample", t_sample), ("module_lwe", t_calc)):
        med, iqr = median_iqr(data)
        row[f"{label}_median_us"] = round(med, 2)
        row[f"{label}_iqr_us"] = round(iqr, 2)
    return row


# ----------------------------------------------------------------------------
# Output
# ----------------------------------------------------------------------------
def print_plain_table(rows):
    header = (f"{'test':<13}{'sigma':>7}{'emp_s':>8}{'fail/trials':>14}"
              f"{'rate':>9}{'95% CI':>20}{'max|noise|':>11}"
              f"{'sample':>9}{'keygen':>9}{'encrypt':>9}{'decrypt':>9}")
    print(header)
    print("-" * len(header))
    for r in rows:
        ci = f"[{r['ci95_low']:.4f},{r['ci95_high']:.4f}]"
        print(f"{r['test']:<13}{r['nominal_sigma']:>7}{r['empirical_sigma']:>8}"
              f"{str(r['failures']) + '/' + str(r['trials']):>14}"
              f"{r['failure_rate']:>9.4f}{ci:>20}{r['noise_max_abs']:>11}"
              f"{r['sample_median_us']:>9}{r['keygen_median_us']:>9}"
              f"{r['encrypt_median_us']:>9}{r['decrypt_median_us']:>9}")
    print("\nTimes are medians in microseconds. 'sample' = error generation only.")
    print(f"Decryption fails when |noise| exceeds about q/4 = {Q // 4}.")


def write_csv(path, rows):
    if not rows:
        return
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {path}")


def main():
    ap = argparse.ArgumentParser(description="LWE error-vector experiment")
    ap.add_argument("--n", type=int, default=64, help="secret dimension")
    ap.add_argument("--m", type=int, default=128, help="number of samples")
    ap.add_argument("--trials", type=int, default=5000, help="trials per test")
    ap.add_argument("--warmup", type=int, default=20, help="untimed warm-up trials")
    ap.add_argument("--module", action="store_true", help="also run Module-LWE tests")
    ap.add_argument("--k", type=int, default=2, help="module rank")
    ap.add_argument("--degree", type=int, default=256, help="polynomial degree")
    ap.add_argument("--module-trials", type=int, default=20)
    ap.add_argument("--out", default="lwe_results.csv")
    ap.add_argument("--no-pin", action="store_true", help="don't pin to one CPU core")
    args = ap.parse_args()

    if not args.no_pin:
        pin_cpu()

    print(f"Plain LWE: n={args.n}, m={args.m}, q={Q}, trials/test={args.trials}\n")
    fixed = build_fixed_inputs(args.n, args.m, args.trials)

    rows = []
    for name, desc, sigma, sampler in TESTS:
        rows.append(run_plain_test(name, desc, sigma, sampler, fixed,
                                   args.n, args.m, args.trials, args.warmup))
    print_plain_table(rows)
    write_csv(args.out, rows)

    if args.module:
        print(f"\nModule-LWE: k={args.k}, degree={args.degree}, "
              f"trials/test={args.module_trials}\n")
        mrows = []
        for name, desc, sigma, sampler in TESTS:
            r = run_module_test(name, desc, sigma, sampler, args.k,
                                args.degree, args.module_trials)
            mrows.append(r)
            print(f"{r['test']:<13} mismatches={r['recovery_mismatches']:<4} "
                  f"max|noise|={r['noise_max_abs']:<5} "
                  f"sample={r['sample_median_us']:>10}us "
                  f"module_lwe={r['module_lwe_median_us']:>10}us")
        write_csv(args.out.replace(".csv", "_module.csv"), mrows)


if __name__ == "__main__":
    main()
