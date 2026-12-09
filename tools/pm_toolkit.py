"""Calculate team-supplied effort estimates, function points and project risk scores."""

import argparse
import math
import sys

FP_WEIGHTS = {
    "EI": (3, 4, 6),
    "EO": (4, 5, 7),
    "EQ": (3, 4, 6),
    "ILF": (7, 10, 15),
    "EIF": (5, 7, 10),
}
COMPLEXITY = ("low", "average", "high")


def pert(optimistic: float, likely: float, pessimistic: float) -> tuple[float, float]:
    """Return the PERT weighted duration and standard deviation in the input time unit."""
    if not all(math.isfinite(v) for v in (optimistic, likely, pessimistic)):
        raise ValueError("Estimates must be finite.")
    if not 0 <= optimistic <= likely <= pessimistic:
        raise ValueError("Require 0 <= optimistic <= likely <= pessimistic.")
    return (optimistic + 4 * likely + pessimistic) / 6, (pessimistic - optimistic) / 6


def risk(likelihood: int, impact: int) -> int:
    """Multiply two team-assigned integer ratings on the SE register's 1–5 scale."""
    if not (1 <= likelihood <= 5 and 1 <= impact <= 5):
        raise ValueError("Likelihood and impact must each be from 1 to 5.")
    return likelihood * impact


def function_points(entries: list) -> int:
    """Calculate unadjusted function points from supplied category, complexity and counts."""
    total = 0
    for category, complexity, value in entries:
        category, complexity = category.upper(), complexity.lower()
        if category not in FP_WEIGHTS or complexity not in COMPLEXITY:
            raise ValueError("Expected EI/EO/EQ/ILF/EIF and low/average/high.")
        count = int(value)
        if count < 0:
            raise ValueError("Function counts must be nonnegative integers.")
        total += FP_WEIGHTS[category][COMPLEXITY.index(complexity)] * count
    return total


def main(argv=None) -> int:
    """Dispatch a single calculation. The tool never creates or changes project records."""
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    estimate = sub.add_parser("pert", help="three-point estimate in one consistent time unit")
    for field in ("optimistic", "likely", "pessimistic"):
        estimate.add_argument(field, type=float)
    scored = sub.add_parser("risk", help="1–5 likelihood times 1–5 impact")
    for field in ("likelihood", "impact"):
        scored.add_argument(field, type=int)
    points = sub.add_parser("fp", help="unadjusted function points")
    points.add_argument(
        "--entry",
        nargs=3,
        action="append",
        required=True,
        metavar=("CATEGORY", "COMPLEXITY", "COUNT"),
    )
    args = parser.parse_args(argv)
    try:
        if args.action == "pert":
            duration, deviation = pert(args.optimistic, args.likely, args.pessimistic)
            print(f"Expected duration: {duration:.2f}; standard deviation: {deviation:.2f}.")
        elif args.action == "risk":
            print(f"Risk score: {risk(args.likelihood, args.impact)} out of 25.")
        else:
            print(f"Unadjusted function points: {function_points(args.entry)}.")
    except ValueError as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
