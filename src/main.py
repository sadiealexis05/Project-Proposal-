
from src.lwe import calculate_lwe


def main():
    # Example LWE matrix from our project.
    matrix = [
        [0, 0, 2418, 23],
        [12, 241, 2415, 23],
        [19, 483, 2413, 23],
        [27, 724, 2410, 22]
    ]

    # Secret vector.
    secret = [0, 1, 1, 1]

    # Different error-vector configurations.
    error_vectors = [
        [0, 0, 0, 0],
        [-1, 0, 1, 0],
        [-2, 0, 1, 0],
        [-3, 2, -1, 3]
    ]

    modulus = 3329

    print("\nLWE Error Vector Experiment")

    for error in error_vectors:

        # Calculate the LWE output.
        result = calculate_lwe(
            matrix,
            secret,
            error,
            modulus
        )

        print("\nError vector:", error)
        print("LWE output:", result)


if __name__ == "__main__":
    main()
