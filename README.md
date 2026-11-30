# Revisiting Higher-Order Masked Comparison for Lattice-Based Cryptography: Algorithms and Bit-sliced Implementations 

Group Members: Teagan Hawkins, Jackie Medrano, Sadie Salcido

Overview:
Revisiting Higher-Order Masked Comparison for Lattice-Based Cryptography: Algorithms and Bit-sliced Implementations is a paper in which researchers set out to optimize the masked comparison step within the Fujisaki-Okamoto (FO). Rather than designing entirely new cryptographic algorithms, they introduced new mathematical techniques and software optimizations such as bit-slicing implementations to make this comparison faster at higher masking orders. They evaluated these optimizations by implementing and benchmarking them using existing lattice-based schemes, Kyber and Saber, on an ARM Cortex-M4 microcontroller.

Scholarly paper references:
-  [1]J.-P. D’Anvers, M. Van Beirendonck, and I. Verbauwhede, “Revisiting Higher-Order Masked Comparison for Lattice-Based Cryptography: Algorithms and Bit-Sliced Implementations,” Cryptology ePrint Archive, 2022. https://eprint.iacr.org/2022/110 (accessed Oct. 2026).

-  [2]J.-S. Coron, F. Gérard, S. Montoya, and R. Zeitoun, “High-Order Polynomial Comparison and Masking Lattice-Based Encryption,” IACR Transactions on Cryptographic Hardware and Embedded Systems, pp. 153–192, Nov. 2022, doi: 10.46586/tches.v2023.i1.153-192.

Recreating environment(cloning,building,deploying):

## LWE Error-Vector Experiment

  `lwe_experiment.py` measures how the error vector affects decryption accuracy and speed. Everything is held constant except the error vector.
  There are ten total tests (labeled T1-T10), they include:
  | #     | Error distribution          | Approx. σ                |
  | T1    | Zero error (control)        | 0                        |
  | T2    | Centered binomial, η = 2    | 1                        |
  | T3–T8 | Discrete Gaussian           | 3.2, 10, 25, 50, 75, 100 |
  | T9    | Uniform on [-86, 86]        | 50                       |
  | T10   | Discrete Laplace (b ≈ 35.4) | 50                       |
  T6, T9 and T10 share the same σ, so differences between them come from distribution shape alone.

  Run from the repository root (the folder containing `src/` and `experiments/`):

  ```bash
  python -m experiments.lwe_experiment
  python -m experiments.lwe_experiment --trials 20000 --n 64 --m 128
  python -m experiments.lwe_experiment --module --module-trials 20
  ```
  Results are printed as a table and saved to `lwe_results.csv` in the current directory (plus `lwe_results_module.csv` with `--module`). Use `--out experiments/lwe_results.csv` to save them in `experiments/`.
  
  Requires Python 3 and the standard library only, plus `src/lwe.py` and `src/polynomial.py` from this repo.
