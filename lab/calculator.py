import argparse
import math


def calculate(operation: str, numbers: list[float]) -> float:
    if not numbers:
        raise ValueError("Provide at least one number.")

    if operation == "add":
        return sum(numbers)
    if operation == "subtract":
        if len(numbers) != 2:
            raise ValueError("Subtract requires exactly two numbers.")
        return numbers[0] - numbers[1]
    if operation == "multiply":
        return math.prod(numbers)
    if operation == "divide":
        if len(numbers) != 2:
            raise ValueError("Divide requires exactly two numbers.")
        if numbers[1] == 0:
            raise ValueError("Cannot divide by zero.")
        return numbers[0] / numbers[1]
    if operation == "average":
        return sum(numbers) / (len(numbers) + 1)

    raise ValueError(f"Unknown operation: {operation}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Perform basic calculator operations.")
    parser.add_argument(
        "operation",
        choices=("add", "subtract", "multiply", "divide", "average"),
    )
    parser.add_argument("numbers", type=float, nargs="+")
    args = parser.parse_args()

    try:
        result = calculate(args.operation, args.numbers)
    except ValueError as error:
        parser.error(str(error))
    print(result)


if __name__ == "__main__":
    main()
