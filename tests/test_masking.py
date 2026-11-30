from src.masking import create_shares, reconstruct_secret


def test_two_shares_reconstruct_secret():
    value = 15

    shares = create_shares(value, 2)

    result = reconstruct_secret(shares)

    assert result == value


def test_three_shares_reconstruct_secret():
    value = 100

    shares = create_shares(value, 3)

    result = reconstruct_secret(shares)

    assert result == value


def test_shares_are_within_modulus():
    shares = create_shares(15, 3)

    for share in shares:
        assert 0 <= share < 3329


def test_negative_value():
    value = -2

    shares = create_shares(value, 2)

    result = reconstruct_secret(shares)

    assert result == 3327
    
def test_invalid_number_of_shares():
    try:
        create_shares(15, 1)
        assert False
    except ValueError:
        assert True


# Tests for the expanded masking implementation.
import pytest
from src import masking as m


# ----------------------------------------
# Arithmetic Masking
# ----------------------------------------

# Run the test using 2, 3, 4, and 5 shares.
@pytest.mark.parametrize('n', [2, 3, 4, 5])
def test_arithmetic_operations(n):

    # Create arithmetic shares for two values.
    a = m.create_shares(25, n)
    b = m.create_shares(40, n)

    # Make sure refreshing does not change the original value.
    assert m.reconstruct_secret(m.refresh_shares(a)) == 25

    # Check that masked addition produces 25 + 40 = 65.
    assert m.reconstruct_secret(m.masked_add(a, b)) == 65

    # Check masked subtraction using modulus 3329.
    # (25 - 40) % 3329 = 3314.
    assert m.reconstruct_secret(m.masked_subtract(a, b)) == 3314


# ----------------------------------------
# Boolean Masking and Operations
# ----------------------------------------

@pytest.mark.parametrize('n', [2, 3, 4, 5])
def test_boolean_operations(n):

    # Create Boolean shares using 4-bit values.
    a = m.create_boolean_shares(10, n, bits=4)
    b = m.create_boolean_shares(12, n, bits=4)

    # Check that the original value can be reconstructed.
    assert m.reconstruct_boolean(a) == 10

    # Compare masked operations with regular bitwise operations.
    assert m.reconstruct_boolean(m.masked_xor(a, b)) == (10 ^ 12)
    assert m.reconstruct_boolean(m.masked_and(a, b, 4)) == (10 & 12)
    assert m.reconstruct_boolean(m.masked_or(a, b, 4)) == (10 | 12)

    # Inverting 1010 produces 0101, which equals 5.
    assert m.reconstruct_boolean(m.masked_not(a, 4)) == 5

    # Create Boolean shares representing zero.
    zero = m.create_boolean_shares(0, n, 4)

    # Zero check should return 1 if the value is zero.
    assert m.reconstruct_boolean(m.masked_zero_check(zero, 4)) == 1

    # Zero check should return 0 if the value is not zero.
    assert m.reconstruct_boolean(m.masked_zero_check(a, 4)) == 0


# ----------------------------------------
# Arithmetic-to-Boolean Conversion (A2B)
# ----------------------------------------

@pytest.mark.parametrize('n', [2, 3, 4, 5])
def test_a2b_conversion(n):

    # Use modulus 256 because A2B requires a power of two.
    # 2^8 = 256.
    shares = m.create_shares(200, n, modulus=256)

    # Convert arithmetic shares into Boolean shares.
    result = m.arithmetic_to_boolean(shares, bits=8)

    # Make sure the conversion preserves the original value.
    assert m.reconstruct_boolean(result) == 200


# ----------------------------------------
# Ciphertext Preprocessing and Comparison
# ----------------------------------------

# Test different share counts and coefficient values.
@pytest.mark.parametrize('n', [2, 3, 4, 5])
@pytest.mark.parametrize('value', [0, 1, 1000, 1664, 1665, 3328])
def test_precalc_and_comparison(n, value):

    # Create arithmetic shares for the selected value.
    shares = m.create_shares(value, n)

    # Calculate the expected compressed coefficient.
    # Compress from modulus 3329 to modulus 1024.
    compressed = ((1024 * value + 3329 // 2) // 3329) % 1024

    # Create an incorrect coefficient to test a mismatch.
    wrong = (compressed + 1) % 1024

    # Matching coefficients should produce a difference of zero.
    assert m.reconstruct_boolean(m.precalc(shares, compressed)) == 0

    # The incorrect coefficient produces -1 modulo 1024.
    assert m.reconstruct_boolean(m.precalc(shares, wrong)) == 1023

    # Masked comparison should return 1 for matching values.
    assert m.reconstruct_boolean(m.masked_compare(shares, compressed)) == 1

    # Masked comparison should return 0 for nonmatching values.
    assert m.reconstruct_boolean(m.masked_compare(shares, wrong)) == 0


# ----------------------------------------
# Randomness Requirements
# ----------------------------------------

@pytest.mark.parametrize('n', [2, 3, 4, 5])
def test_randomness_requirements(n):

    # Calculate the number of unique pairs of shares.
    pairs = n * (n - 1) // 2

    # Get the randomness requirements for 12-bit values.
    result = m.randomness_requirements(n, bits=12)

    # Check the intended masking order and share generation.
    assert result['masking_order'] == n - 1
    assert result['share_generation'] == n - 1

    # Refreshing, AND, and OR require randomness for each pair.
    assert result['share_refreshing'] == pairs
    assert result['masked_and'] == pairs
    assert result['masked_or'] == pairs

    # XOR and NOT do not require additional randomness.
    assert result['masked_xor'] == 0
    assert result['masked_not'] == 0

    # Check the randomness needed for 12-bit operations.
    assert result['zero_check'] == 12 * pairs
    assert result['masked_and_random_bits'] == 12 * pairs


# ----------------------------------------
# Vector Masking
# ----------------------------------------

# Test different share counts using the secret and error
# vectors from our LWE experiments.
@pytest.mark.parametrize('n', [2, 3, 4, 5])
@pytest.mark.parametrize('vector', [[0, 0, 0, 0], [-1, 0, 1, 0],
                                   [-2, 0, 1, 0], [-3, 2, -1, 3],
                                   [0, 1, 1, 1]])
def test_vector_masking(n, vector):

    # Split the original vector into random share vectors.
    shares = m.create_vector_shares(vector, n)

    # Check that the correct number of shares was created.
    assert len(shares) == n

    # Make sure each share has the same length as the vector.
    assert all(len(s) == len(vector) for s in shares)

    # Check reconstruction using modular arithmetic.
    assert m.reconstruct_vector(shares) == [v % 3329 for v in vector]

    # Check reconstruction of positive and negative values.
    assert m.reconstruct_signed_vector(shares) == vector

    # Refresh the shares using new random values.
    refreshed = m.refresh_vector_shares(shares)

    # Make sure refreshing does not change the original vector.
    assert m.reconstruct_signed_vector(refreshed) == vector
