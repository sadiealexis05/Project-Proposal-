# Revisiting Higher-Order Masked Comparison for Lattice-Based Cryptography

**Group Members:** Teagan Hawkins, Jackie Medrano, Sadie Salcido

## Project Overview

This project is based on the research paper *Revisiting Higher-Order Masked Comparison for Lattice-Based Cryptography: Algorithms and Bit-Sliced Implementations* by J.-P. D’Anvers, M. Van Beirendonck, and I. Verbauwhede.

This paper investigates how researchers set out to optimize the masked comparison step within the Fujisaki-Okamoto (FO). Rather than designing entirely new cryptographic algorithms, they introduced new mathematical techniques and software optimizations such as bit-slicing implementations to make this comparison faster at higher masking orders. They evaluated these optimizations by implementing and benchmarking them on an ARM Cortex-M4 microcontroller using existing lattice-based schemes, Kyber and Saber.

**Project scope:** This is an EDUCATIONAL research implementation inspired by the selected research paper. It does not reproduce the complete Kyber or Saber cryptographic schemes, the full Fujisaki-Okamoto transformation, or every masked comparison algorithm presented in the paper.

## Project Objectives

- Implement polynomial arithmetic and modular operations used in lattice-based cryptography.
- Explore LWE and Module-LWE calculations.
- Implement arithmetic and Boolean secret-sharing operations.
- Explore masked comparison concepts based on the selected research paper.
- Investigate how different LWE error-vector configurations affect results.
- Test the implementation and evaluate its functionality.

## Implemented Functionality Segments

### Polynomial Arithmetic (`src/polynomial.py`)

- Polynomial addition.
- Polynomial multiplication.
- Modular coefficient arithmetic.
- Polynomial reduction using the relation \(x^n + 1 = 0\).
- Polynomial multiplication in a ring.

### LWE and Module-LWE (`src/lwe.py`)

- Matrix-vector multiplication modulo a specified modulus.
- Addition of an error vector.
- LWE calculations using a matrix, secret vector, and error vector.
- Polynomial matrix-vector multiplication.
- Module-LWE calculations using polynomial operations.

The implementation uses a default modulus of 3329.

### Masking and Secret Sharing (`src/masking.py`)

- Arithmetic secret sharing and reconstruction.
- Share refreshing.
- Masked addition and subtraction.
- Boolean secret sharing and reconstruction.
- Masked Boolean operations, including XOR, NOT, AND, and OR.
- Masked zero checking.
- Masked binary addition.
- Arithmetic-to-Boolean conversion.
- Preprocessing and masked comparison operations.
- Vector sharing and reconstruction.
- Masking order study: benchmarks the masked operations at increasing masking orders to measure correctness and performance (see Section 5).

These functions provide an educational implementation of masking concepts related to the selected research paper.

### Ciphertext Comparison (`src/comparison.py`)

Includes a basic comparison function that checks whether two lists contain the same values. This provides a simple comparison baseline and is not a replacement for the secure higher-order masked comparison algorithms described in the research paper.

## 4. LWE Demonstration – LWE Error-Vector Experiment

The project includes a demonstration in `src/main.py`.

Run it from the project root:

```bash
python -m src.main
```

The demonstration uses:

- A fixed 4 × 4 matrix.
- Secret vector `[0, 1, 1, 1]`.
- Modulus `3329`.
- Four different error-vector configurations.

The matrix, secret vector, and modulus remain constant while the error vector changes. The program prints the resulting LWE outputs to demonstrate how different error values affect the calculations.


Additional experiments developed in `experiments/lwe_experiment.py` investigate how different error-vector distributions affect LWE encryption and decryption behavior.

The experiment holds the matrix, secret, encryption randomness, message bits, modulus, and dimensions constant while varying the error distribution.

There are ten total tests (labeled T1-T10), they include:
  | #     | Error distribution          | Approx. σ                |
  | T1    | Zero error (control)        | 0                        |
  | T2    | Centered binomial, η = 2    | 1                        |
  | T3–T8 | Discrete Gaussian           | 3.2, 10, 25, 50, 75, 100 |
  | T9    | Uniform on [-86, 86]        | 50                       |
  | T10   | Discrete Laplace (b ≈ 35.4) | 50                       |
  T6, T9 and T10 share the same σ, so differences between them come from distribution shape alone.
  
The experiment measures:

- Decryption failure rates.
- Error-related noise.
- Key generation, encryption, and decryption execution times.
- Statistical confidence intervals.
- Results across different error distributions.


### Running the Experiment

From the project root:

```bash
python -m experiments.lwe_experiment
```

For a smaller test run:

```bash
python -m experiments.lwe_experiment --trials 10 --warmup 1
```

For a larger experiment:

```bash
python -m experiments.lwe_experiment --trials 20000 --n 64 --m 128
```

To include the optional Module-LWE experiment:

```bash
python -m experiments.lwe_experiment --module --module-trials 20
```

Results are printed in the terminal and saved to CSV files. These files are generated when the experiment is run.

## 5. Masking Order Experiment

`src/masking.py` also includes a study of how increasing the masking order affects correctness and performance. A masking order of *d* uses *d* + 1 shares, so a higher order means more shares per value.

The experiment tests each of the following operations at masking orders 1 through 6:

- Arithmetic share creation and reconstruction.
- Arithmetic share refreshing.
- Boolean share creation and reconstruction.
- Vector sharing and refreshing (256 coefficients).
- Masked AND and masked OR.
- Arithmetic-to-Boolean (A2B) conversion.
- Masked comparison (`precalc` + zero check).

For each operation and order, the experiment measures:

- **Correctness:** the share of trials where the reconstructed (unmasked) output matches the plain computation. For masked comparison, half of the trials use a matching public value and half use a non-matching one.
- **Performance:** mean and standard deviation of time per call in milliseconds. Inputs are generated before timing starts, so only the masked operation is measured.
- **Slowdown:** time relative to order 1.
- **Scaling:** an estimated exponent *k* in time ≈ shares^*k*, from the first and last orders tested.

### Running the Masking Order Experiment

From the project root:

```bash
python -m src.masking
```

To customize the orders, trial counts, or seed:

```python
from src.masking import run_order_study

results = run_order_study(
    orders=range(1, 9),   # masking orders to test (shares = order + 1)
    trials=500,           # trials for light operations
    heavy_trials=50,      # trials for A2B and masked comparison
    seed=1,               # reproducible inputs
)
```

`results` is a dictionary mapping each operation name to a list of per-order rows, which can be plotted or saved.

### Example Results

Example run with the default settings (orders 1-6, seed 42). Slowdown is at order 6 compared with order 1:

| Operation                    | Correct (all orders) | Slowdown at order 6 | Scaling (time ~ shares^k) |
|------------------------------|----------------------|---------------------|---------------------------|
| Arithmetic share/reconstruct | 100%                 | ~3x                 | ~0.9                      |
| Boolean share/reconstruct    | 100%                 | ~2x                 | ~0.5                      |
| Masked OR                    | 100%                 | ~4x                 | ~1.2                      |
| Masked AND                   | 100%                 | ~6x                 | ~1.4                      |
| Vector share + refresh (256) | 100%                 | ~7x                 | ~1.6                      |
| Arithmetic refresh           | 100%                 | ~9x                 | ~1.8                      |
| Masked comparison            | 100%                 | ~14x                | ~2.1                      |
| A2B conversion               | 100%                 | ~15x                | ~2.2                      |

Observations:

- Masking order did not change correctness. Each operation is an exact algebraic identity, so every operation was correct at every order tested.
- Cost grows roughly quadratically with the number of shares for operations built from pairwise masked ANDs (refreshing, A2B, and masked comparison). This is consistent with the number of fresh random values needed, which grows as *n*(*n* − 1)/2 for *n* shares.
- A2B conversion and masked comparison are the most expensive operations because they chain many masked ANDs.

These timings are Python-level measurements that depend on hardware and Python version, and the fastest operations have large run-to-run variation, so the results should be read as trends rather than exact numbers. They are not comparable to the ARM Cortex-M4 benchmarks in the research paper, and they do not demonstrate side-channel security.

##  Environment Setup
### Requirements

- Python 3
- pip
- Git

### Clone the Repository

```bash
git clone https://github.com/sadiealexis05/Project-Proposal-.git
cd Project-Proposal-
```

### Create a Virtual Environment

For macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

For Windows:

```bash
python -m venv .venv
.venv\Scripts\activate
```

### Install Dependencies

```bash
pip install -r requirements.txt
```

##  Running the Tests

From the project root directory:

```bash
pytest
```

The test suite covers polynomial arithmetic, LWE and Module-LWE operations, masking, and ciphertext comparison.

##  Working Functionality & Limitations

### Working Functionality

- Polynomial addition, multiplication, and ring reduction.
- LWE matrix-vector calculations and error-vector addition.
- Basic Module-LWE polynomial calculations.
- Arithmetic and Boolean secret sharing.
- Masked arithmetic and Boolean operations.
- Masked comparison-related operations.
- Basic ciphertext equality comparison.
- LWE error-vector demonstration.
- LWE error-distribution experiment.
- Masking order study (correctness and performance at orders 1-6).

### Limitations

- The project does not implement complete Kyber or Saber cryptographic schemes.
- The full Fujisaki-Okamoto transformation is not implemented.
- Not every higher-order masked comparison algorithm from the selected paper is reproduced.
- The complete bit-sliced implementation and optimizations from the paper are not reproduced.
- The basic ciphertext comparison function is not a secure, constant-time masked comparison algorithm.
- The project does not provide a complete cryptographic security evaluation.
- Python's standard `random` module is used for share generation in the current educational implementation; it is not a cryptographically secure random-number generator.
- The masking order study measures Python execution time and algebraic correctness only. It does not evaluate side-channel resistance, and its timings are not comparable to the microcontroller results in the paper.
- The study covers masking orders 1-6 by default; results at higher orders were not tested.

The LWE error-vector experiment examines LWE behavior separately. Its results should not be interpreted as proving the security or correctness of the masked comparison implementation.

## Connection to the Research Paper

The selected paper focuses on improving higher-order masked comparison for lattice-based cryptography.

Our project explores related mathematical and programming concepts, including polynomial arithmetic, LWE calculations, secret sharing, and masked comparison-related operations.

The LWE error-vector experiment provides an additional investigation of how different error distributions affect LWE decryption behavior and execution measurements.

The masking order study examines how the cost of masked operations grows with the masking order, which relates to the paper's motivation for making higher-order masked comparison faster.

Together, these components provide an educational exploration of lattice-based cryptography and masking techniques. They are not intended to represent a complete reproduction of the original research.

##  Scholarly References

**[1] Primary Research Paper**

J.-P. D’Anvers, D. Heinz, P. Pessl, M. Van Beirendonck, and I. Verbauwhede, “Higher-Order Masked Ciphertext Comparison for Lattice-Based Cryptography,” *IACR Transactions on Cryptographic Hardware and Embedded Systems*, vol. 2022, no. 2, pp. 115–139, 2022. doi: 10.46586/tches.v2022.i2.115-139.

**[2] Second Selected Research Paper**

J.-P. D’Anvers, M. Van Beirendonck, and I. Verbauwhede, “Revisiting Higher-Order Masked Comparison for Lattice-Based Cryptography: Algorithms and Bit-Sliced Implementations,” *IEEE Transactions on Computers*, vol. 72, no. 2, pp. 321–332, 2023. doi: 10.1109/TC.2022.3197074.

##  AI Usage and Acknowledgment

AI assistance was used during project development for programming guidance, debugging support, explanations of cryptographic concepts, and documentation assistance.

The `AI_AUDIT.md` file documents AI usage and references that were checked during the project.
