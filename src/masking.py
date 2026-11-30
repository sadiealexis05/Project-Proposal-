import math
import random
import time

# Masking operations based on the research paper:
# Revisiting Higher-Order Masked Comparison for
# Lattice-Based Cryptography (2022).
#
# This code is intended for educational purposes.
# Python's random module is not cryptographically secure.


# ----------------------------------------
# Arithmetic Masking
# ----------------------------------------

def create_shares(value, num_shares, modulus=3329):
    """
    Split a value into random additive shares.
    The shares add up to the original value modulo q.
    """

    shares = []

    if num_shares < 2:
        raise ValueError("At least 2 shares are required.")

    if modulus < 2:
        raise ValueError("Invalid modulus.")

    # Generate random shares except for the last one.
    for i in range(num_shares - 1):
        random_share = random.randrange(modulus)
        shares.append(random_share)

    # Calculate the final share.
    total = sum(shares)
    last_share = (value - total) % modulus

    shares.append(last_share)

    return shares


def reconstruct_secret(shares, modulus=3329):
    """
    Reconstruct the original value from its shares.
    """

    total = sum(shares)

    return total % modulus


def refresh_shares(shares, modulus=3329):
    """
    Generate new shares without changing the original value.
    """

    refreshed = shares.copy()

    for i in range(len(refreshed)):
        for j in range(i + 1, len(refreshed)):
            r = random.randrange(modulus)

            # Add randomness to one share and subtract
            # it from another to preserve the original value.
            refreshed[i] = (refreshed[i] + r) % modulus
            refreshed[j] = (refreshed[j] - r) % modulus

    return refreshed


def masked_add(a, b, modulus=3329):
    """
    Add two arithmetic masked values.
    """

    if len(a) != len(b):
        raise ValueError("Share counts must match.")

    result = []

    for i in range(len(a)):
        result.append((a[i] + b[i]) % modulus)

    return result


def masked_subtract(a, b, modulus=3329):
    """
    Subtract two arithmetic masked values.
    """

    if len(a) != len(b):
        raise ValueError("Share counts must match.")

    result = []

    for i in range(len(a)):
        result.append((a[i] - b[i]) % modulus)

    return result


# ----------------------------------------
# Boolean Masking
# Paper Section 2.2
# ----------------------------------------

def create_boolean_shares(value, num_shares, bits=12):
    """
    Split a value into Boolean shares using XOR.
    """

    if num_shares < 2:
        raise ValueError("At least 2 shares are required.")

    if bits < 1 or not 0 <= value < (1 << bits):
        raise ValueError("Invalid value or bit width.")

    shares = []
    last_share = value

    # Generate random Boolean shares.
    for i in range(num_shares - 1):
        random_share = random.getrandbits(bits)
        shares.append(random_share)

        last_share ^= random_share

    shares.append(last_share)

    return shares


def reconstruct_boolean(shares):
    """
    Reconstruct the original Boolean masked value.
    """

    result = 0

    for share in shares:
        result ^= share

    return result


# ----------------------------------------
# Masked Boolean Operations
# Paper Section 3.2
# ----------------------------------------

def masked_xor(a, b):
    """
    Perform XOR on two Boolean masked values.
    """

    if len(a) != len(b):
        raise ValueError("Share counts must match.")

    result = []

    for i in range(len(a)):
        result.append(a[i] ^ b[i])

    return result


def masked_not(shares, bits=12):
    """
    Perform NOT by inverting one share.
    """

    result = shares.copy()
    mask = (1 << bits) - 1

    result[0] ^= mask

    return result


def masked_and(a, b, bits=12):
    """
    Perform a masked AND using fresh random values.
    """

    if len(a) != len(b):
        raise ValueError("Share counts must match.")

    num_shares = len(a)
    result = []

    # Perform AND on matching shares.
    for i in range(num_shares):
        result.append(a[i] & b[i])

    # Process each pair of shares using fresh randomness.
    for i in range(num_shares):
        for j in range(i + 1, num_shares):

            r = random.getrandbits(bits)

            cross = r ^ (a[i] & b[j])
            cross ^= (a[j] & b[i])

            result[i] ^= r
            result[j] ^= cross

    return result


def masked_or(a, b, bits=12):
    """
    Perform a masked OR using AND and NOT.
    """

    # De Morgan's law: A OR B = NOT(NOT A AND NOT B)
    not_a = masked_not(a, bits)
    not_b = masked_not(b, bits)

    result = masked_and(not_a, not_b, bits)

    return masked_not(result, bits)


def masked_zero_check(shares, bits=12):
    """
    Check if a Boolean masked value equals zero.

    Returns masked shares of the result.
    1 means equal to zero.
    0 means not equal to zero.
    """

    result = [0] * len(shares)

    # Check every bit without reconstructing the value.
    for bit in range(bits):

        bit_shares = []

        for share in shares:
            bit_shares.append((share >> bit) & 1)

        result = masked_or(result, bit_shares, bits=1)

    return masked_not(result, bits=1)


# ----------------------------------------
# Arithmetic-to-Boolean Conversion (A2B)
# Paper Section 3.1
# ----------------------------------------

def masked_binary_add(a, b, bits):
    """
    Add two Boolean masked values modulo 2**bits.
    """

    if len(a) != len(b):
        raise ValueError("Share counts must match.")

    num_shares = len(a)

    carry = [0] * num_shares
    result = [0] * num_shares

    # Add the values one bit at a time.
    for bit in range(bits):

        a_bit = []
        b_bit = []

        for i in range(num_shares):
            a_bit.append((a[i] >> bit) & 1)
            b_bit.append((b[i] >> bit) & 1)

        partial = masked_xor(a_bit, b_bit)
        sum_bit = masked_xor(partial, carry)

        for i in range(num_shares):
            result[i] |= sum_bit[i] << bit

        # Calculate the carry for the next bit.
        carry_a = masked_and(a_bit, b_bit, bits=1)
        carry_b = masked_and(partial, carry, bits=1)

        carry = masked_xor(carry_a, carry_b)

    return result


def arithmetic_to_boolean(shares, bits=12):
    """
    Convert arithmetic shares into Boolean shares
    without reconstructing the original value.

    Only works with arithmetic modulo 2**bits.
    """

    num_shares = len(shares)
    result = [0] * num_shares

    for share in shares:

        boolean_shares = create_boolean_shares(
            share % (1 << bits),
            num_shares,
            bits
        )

        result = masked_binary_add(
            result,
            boolean_shares,
            bits
        )

    return result


# ----------------------------------------
# Ciphertext Preprocessing
# Paper Section 3.1, Equation 8
# ----------------------------------------

def precalc(shares, public_value, modulus=3329,
            compressed_modulus=1024):
    """
    Prepare an arithmetic masked coefficient
    for comparison with a public compressed coefficient.
    """

    if modulus < 2 or modulus % 2 == 0:
        raise ValueError("An odd modulus is required.")

    if compressed_modulus < 2 or (
        compressed_modulus & (compressed_modulus - 1)
    ):
        raise ValueError("Expected a power-of-two modulus.")

    num_shares = len(shares)

    # Calculate the precision needed for rounding.
    tau = (2 * modulus * num_shares).bit_length()

    scale = 1 << tau
    new_modulus = compressed_modulus * scale
    bits = new_modulus.bit_length() - 1

    scaled = []

    # Scale each share separately.
    for share in shares:

        value = (
            scale * compressed_modulus * share
        ) // modulus

        scaled.append(value % new_modulus)

    # Subtract the public value and add rounding.
    scaled[0] = (
        scaled[0]
        - public_value * scale
        + scale // 2
    ) % new_modulus

    # Convert the arithmetic shares to Boolean shares.
    boolean_shares = arithmetic_to_boolean(scaled, bits)

    result = []

    for share in boolean_shares:
        result.append(share >> tau)

    return result


# ----------------------------------------
# Simple Masked Comparison
# Based on Algorithm 7
# ----------------------------------------

def masked_compare(shares, public_value, modulus=3329,
                   compressed_modulus=1024):
    """
    Compare a masked coefficient with a public
    compressed coefficient.

    Returns Boolean shares of the comparison result.
    """

    difference = precalc(
        shares,
        public_value,
        modulus,
        compressed_modulus
    )

    bits = compressed_modulus.bit_length() - 1

    return masked_zero_check(difference, bits)


# ----------------------------------------
# Randomness Requirements
# ----------------------------------------

def randomness_requirements(num_shares, bits=12):
    """
    Calculate the number of random values needed
    for the basic masking operations.
    """

    if num_shares < 2:
        raise ValueError("At least 2 shares are required.")

    pairs = num_shares * (num_shares - 1) // 2

    return {
        "masking_order": num_shares - 1,
        "share_generation": num_shares - 1,
        "share_refreshing": pairs,
        "masked_xor": 0,
        "masked_not": 0,
        "masked_and": pairs,
        "masked_or": pairs,
        "zero_check": bits * pairs,
        "masked_and_random_bits": bits * pairs
    }

# ----------------------------------------
# Vector Masking
# ----------------------------------------

def create_vector_shares(vector, num_shares, modulus=3329):
    """
    Split a vector into multiple arithmetic share vectors.
    """

    if num_shares < 2:
        raise ValueError("At least 2 shares are required.")

    if modulus < 2:
        raise ValueError("Invalid modulus.")

    shares = []

    # Create an empty vector for each share.
    for i in range(num_shares):
        shares.append([])

    # Mask each value in the original vector.
    for value in vector:
        value_shares = create_shares(
            value, num_shares, modulus
        )

        for i in range(num_shares):
            shares[i].append(value_shares[i])

    return shares


def reconstruct_vector(shares, modulus=3329):
    """
    Reconstruct the original vector using modular addition.
    """

    result = []

    # Reconstruct each coefficient in the vector.
    for i in range(len(shares[0])):
        total = 0

        for share in shares:
            total += share[i]

        result.append(total % modulus)

    return result


def refresh_vector_shares(shares, modulus=3329):
    """
    Refresh vector shares without changing
    the original vector.
    """

    refreshed = []

    # Copy the original shares.
    for share in shares:
        refreshed.append(share.copy())

    # Refresh each coefficient in the vector.
    for i in range(len(shares[0])):
        coefficient_shares = []

        for share in shares:
            coefficient_shares.append(share[i])

        new_shares = refresh_shares(
            coefficient_shares, modulus
        )

        for j in range(len(shares)):
            refreshed[j][i] = new_shares[j]

    return refreshed


def reconstruct_signed_vector(shares, modulus=3329):
    """
    Reconstruct a vector using signed coefficients.
    """

    vector = reconstruct_vector(shares, modulus)
    result = []

    # Convert modular values into signed values.
    for value in vector:
        if value > modulus // 2:
            value -= modulus

        result.append(value)

    return result


# ----------------------------------------
# Masking Order Experiment
# Correctness and Performance vs. Masking Order
# ----------------------------------------
#
# A masking order d uses d + 1 shares. This section runs each
# masked operation at increasing orders and records:
#   - correctness: how often the unmasked result is right
#   - performance: mean/std time per call, and slowdown vs.
#     the lowest order tested
#
# Inputs are generated outside the timed region so only the
# masked operation itself is measured.

Q = 3329
COMPRESSED_Q = 1024


def compress(x, modulus=Q, compressed_modulus=COMPRESSED_Q):
    """
    Round x * compressed_modulus / modulus to the nearest
    integer (ties round up), modulo compressed_modulus.
    """

    return ((2 * x * compressed_modulus + modulus)
            // (2 * modulus)) % compressed_modulus


def run_benchmark(setup, run, check, trials):
    """
    Run one operation repeatedly and collect statistics.

    setup() -> inputs (not timed)
    run(inputs) -> output (timed)
    check(inputs, output) -> True if the result is correct
    """

    correct = 0
    times = []

    for _ in range(trials):
        inputs = setup()

        start = time.perf_counter()
        output = run(inputs)
        times.append(time.perf_counter() - start)

        if check(inputs, output):
            correct += 1

    mean = sum(times) / len(times)
    variance = sum((t - mean) ** 2 for t in times) / len(times)

    return {
        "trials": trials,
        "correct": correct,
        "accuracy": correct / trials,
        "mean_ms": mean * 1000,
        "std_ms": math.sqrt(variance) * 1000,
    }


# ---- Test cases: each returns (setup, run, check) ----

def case_arithmetic_roundtrip(n):
    def setup():
        return random.randrange(Q)

    def run(value):
        return create_shares(value, n, Q)

    def check(value, shares):
        return len(shares) == n and reconstruct_secret(shares, Q) == value

    return setup, run, check


def case_refresh(n):
    def setup():
        value = random.randrange(Q)
        return value, create_shares(value, n, Q)

    def run(data):
        return refresh_shares(data[1], Q)

    def check(data, refreshed):
        return reconstruct_secret(refreshed, Q) == data[0]

    return setup, run, check


def case_boolean_roundtrip(n):
    def setup():
        return random.getrandbits(12)

    def run(value):
        return create_boolean_shares(value, n, 12)

    def check(value, shares):
        return len(shares) == n and reconstruct_boolean(shares) == value

    return setup, run, check


def case_vector_roundtrip(n, length=256):
    def setup():
        return [random.randrange(Q) for _ in range(length)]

    def run(vector):
        return refresh_vector_shares(
            create_vector_shares(vector, n, Q), Q
        )

    def check(vector, shares):
        return reconstruct_vector(shares, Q) == vector

    return setup, run, check


def case_masked_and(n):
    def setup():
        x = random.getrandbits(12)
        y = random.getrandbits(12)
        return (x, y,
                create_boolean_shares(x, n, 12),
                create_boolean_shares(y, n, 12))

    def run(data):
        return masked_and(data[2], data[3], 12)

    def check(data, out):
        return reconstruct_boolean(out) == (data[0] & data[1])

    return setup, run, check


def case_masked_or(n):
    def setup():
        x = random.getrandbits(12)
        y = random.getrandbits(12)
        return (x, y,
                create_boolean_shares(x, n, 12),
                create_boolean_shares(y, n, 12))

    def run(data):
        return masked_or(data[2], data[3], 12)

    def check(data, out):
        return reconstruct_boolean(out) == (data[0] | data[1])

    return setup, run, check


def case_a2b(n):
    def setup():
        value = random.getrandbits(12)
        # A2B works modulo 2**bits, so share modulo 4096.
        return value, create_shares(value, n, 1 << 12)

    def run(data):
        return arithmetic_to_boolean(data[1], 12)

    def check(data, out):
        return reconstruct_boolean(out) == data[0]

    return setup, run, check


def case_masked_compare(n):
    def setup():
        x = random.randrange(Q)
        should_match = random.random() < 0.5
        target = compress(x)

        if should_match:
            public_value = target
        else:
            public_value = (
                target + random.randrange(1, COMPRESSED_Q)
            ) % COMPRESSED_Q

        return should_match, create_shares(x, n, Q), public_value

    def run(data):
        return masked_compare(data[1], data[2], Q, COMPRESSED_Q)

    def check(data, out):
        return reconstruct_boolean(out) == int(data[0])

    return setup, run, check


# (name, factory, is_heavy)
# Heavy operations run fewer trials because they scale steeply.
OPERATIONS = [
    ("arithmetic share/reconstruct", case_arithmetic_roundtrip, False),
    ("arithmetic refresh",           case_refresh,              False),
    ("boolean share/reconstruct",    case_boolean_roundtrip,    False),
    ("vector share+refresh (256)",   case_vector_roundtrip,     False),
    ("masked AND",                   case_masked_and,           False),
    ("masked OR",                    case_masked_or,            False),
    ("A2B conversion",               case_a2b,                  True),
    ("masked compare",               case_masked_compare,       True),
]


def run_order_experiment(orders=range(1, 7), trials=200,
                    heavy_trials=20, seed=None, verbose=True):
    """
    Test every operation at each masking order.

    orders       - masking orders to test (shares = order + 1)
    trials       - trials for light operations
    heavy_trials - trials for A2B and masked compare
    seed         - optional seed for reproducible inputs

    Returns {operation_name: [row, ...]}, one row per order.
    """

    if seed is not None:
        random.seed(seed)

    orders = list(orders)
    results = {}

    for name, factory, heavy in OPERATIONS:
        count = heavy_trials if heavy else trials
        rows = []

        for order in orders:
            n = order + 1
            setup, run, check = factory(n)
            row = run_benchmark(setup, run, check, count)
            row["order"] = order
            row["shares"] = n
            rows.append(row)

        base = rows[0]["mean_ms"]
        for row in rows:
            row["slowdown"] = row["mean_ms"] / base if base else float("nan")

        results[name] = rows

        if verbose:
            print_operation_table(name, rows)

    if verbose:
        print_summary(results)

    return results


def empirical_exponent(rows):
    """
    Estimate k in time ~ shares**k from the first and last rows.
    """

    first, last = rows[0], rows[-1]

    if (len(rows) < 2 or first["mean_ms"] <= 0
            or last["mean_ms"] <= 0):
        return float("nan")

    return (math.log(last["mean_ms"] / first["mean_ms"])
            / math.log(last["shares"] / first["shares"]))


def print_operation_table(name, rows):
    print(f"\n{name}  ({rows[0]['trials']} trials per order)")
    print("-" * 66)
    print(f"{'Order':>5} {'Shares':>6} {'Correct':>9} "
          f"{'Mean ms':>10} {'Std ms':>9} {'Slowdown':>9}")

    for r in rows:
        print(f"{r['order']:>5} {r['shares']:>6} "
              f"{r['accuracy'] * 100:>8.1f}% "
              f"{r['mean_ms']:>10.4f} {r['std_ms']:>9.4f} "
              f"{r['slowdown']:>8.1f}x")

    print(f"Empirical scaling: time ~ shares^"
          f"{empirical_exponent(rows):.2f}")


def print_summary(results):
    print("\n" + "=" * 66)
    print("SUMMARY")
    print("=" * 66)
    print(f"{'Operation':<30} {'Min acc.':>9} {'Scaling':>10} "
          f"{'Slowdown':>10}")

    for name, rows in results.items():
        min_acc = min(r["accuracy"] for r in rows) * 100
        print(f"{name:<30} {min_acc:>8.1f}% "
              f"{'n^' + format(empirical_exponent(rows), '.2f'):>10} "
              f"{rows[-1]['slowdown']:>9.1f}x")

    last = results["masked AND"][-1]["shares"]
    print("\nTheoretical randomness (masked AND, fresh values per call):")
    for order in range(1, last):
        need = randomness_requirements(order + 1)
        print(f"  order {order}: {need['masked_and']} values")

    failures = [name for name, rows in results.items()
                if any(r["correct"] != r["trials"] for r in rows)]

    if failures:
        print("\nWARNING: incorrect results in: " + ", ".join(failures))
    else:
        print("\nAll operations were correct at every order tested.")


if __name__ == "__main__":
    run_order_experiment(orders=range(1, 7), trials=200,
                    heavy_trials=20, seed=42)
