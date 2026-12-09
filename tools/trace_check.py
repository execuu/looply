"""Check links between the LOOPLY requirement and acceptance-case CSVs."""

import argparse
import ast
import csv
import re
import sys
from pathlib import Path

REQ_FIELDS = {
    "id",
    "statement",
    "source",
    "priority",
    "need",
    "use_case",
    "design",
    "code",
    "fit",
    "method",
    "test_id",
    "status",
}
CASE_FIELDS = {
    "test_id",
    "requirement_id",
    "verification_method",
    "procedure_and_expected_result",
    "execution_status",
}


def read_table(file: Path, fields: set[str], key: str) -> dict[str, dict]:
    """Load an indexed CSV, rejecting duplicate IDs, missing columns and empty cells."""
    with file.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        header = reader.fieldnames or []
        if len(set(header)) != len(header):
            raise ValueError(f"{file}: duplicate column names")
        missing = fields.difference(header)
        if missing:
            raise ValueError(f"{file}: missing columns: {', '.join(sorted(missing))}")
        rows = {}
        for raw in reader:
            if None in raw or any(raw[c] is None for c in header):
                raise ValueError(f"{file}:{reader.line_num}: wrong number of columns")
            row = {k: v.strip() for k, v in raw.items()}
            empty = sorted(c for c in fields if not row[c])
            if empty:
                raise ValueError(f"{file}:{reader.line_num}: empty {', '.join(empty)}")
            ident = row[key]
            if ident in rows:
                raise ValueError(f"{file}:{reader.line_num}: duplicate {ident}")
            rows[ident] = row
        if not rows:
            raise ValueError(f"{file}: empty table")
        return rows


def ids(value: str) -> set[str]:
    """Return the individual IDs from a CSV cell containing one or more references."""
    return {part.strip() for part in re.split(r"[,;]", value) if part.strip()}


def test_names(root: Path) -> set[str]:
    """Read named test functions from project tests without importing or running them."""
    names = set()
    for file in (root / "tests").rglob("test_*.py"):
        tree = ast.parse(file.read_text(encoding="utf-8"), filename=str(file))
        names.update(
            n.name
            for n in ast.walk(tree)
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith("test_")
        )
    return names


def validate(requirements: dict, cases: dict, root: Path, release: bool) -> list[str]:
    """Check reciprocal links, real source references, verification methods and release status."""
    errors = []
    declared = {(rid, tid) for rid, r in requirements.items() for tid in ids(r["test_id"])}
    linked = {(rid, tid) for tid, case in cases.items() for rid in ids(case["requirement_id"])}
    for rid, tid in sorted(declared - linked):
        errors.append(f"{rid} -> {tid}: missing matching case-to-requirement link")
    for rid, tid in sorted(linked - declared):
        errors.append(f"{tid} -> {rid}: missing matching requirement-to-case link")
    for rid, tid in sorted(declared & linked):
        if requirements[rid]["method"].lower() != cases[tid]["verification_method"].lower():
            errors.append(f"{rid} / {tid}: verification method differs")
    available_tests = test_names(root)
    for rid, r in requirements.items():
        if r["method"].casefold() not in {"test", "analysis", "inspection", "demonstration"}:
            errors.append(f"{rid}: unknown verification method {r['method']!r}")
        if not ids(r["test_id"]):
            errors.append(f"{rid}: no acceptance case IDs")
        path = r["code"].removesuffix(" (contract only)")
        if path.startswith("src/") and not (root / path).is_file():
            errors.append(f"{rid}: missing code path {path}")
        supporting = r.get("test_source", "")
        if supporting.startswith("test_") and supporting not in available_tests:
            errors.append(f"{rid}: missing supporting test {supporting}")
        if release:
            status = r["status"].casefold()
            if status.startswith("deferred") and re.search(r"deferred\s*[:;–-]\s*\S", status):
                continue
            if status != "implemented":
                errors.append(f"{rid}: release status is {r['status']!r}")
            if not path.startswith("src/") or r["code"].endswith("(contract only)"):
                errors.append(f"{rid}: release implementation path is missing")
            for tid in sorted(ids(r["test_id"]) & cases.keys()):
                if cases[tid]["execution_status"].casefold() not in {"pass", "passed"}:
                    errors.append(f"{rid} / {tid}: release acceptance result is not passing")
    for tid, case in cases.items():
        if not ids(case["requirement_id"]):
            errors.append(f"{tid}: no requirement IDs")
    return errors


def main(argv=None) -> int:
    """Validate a pair of traceability files and print their reported coverage of the release."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("requirements", type=Path)
    parser.add_argument("test_cases", type=Path)
    parser.add_argument(
        "--root", type=Path, default=Path.cwd(), help="project root for source paths"
    )
    parser.add_argument(
        "--release", action="store_true", help="also require final statuses/results"
    )
    args = parser.parse_args(argv)
    try:
        requirements = read_table(args.requirements, REQ_FIELDS, "id")
        cases = read_table(args.test_cases, CASE_FIELDS, "test_id")
        errors = validate(requirements, cases, args.root, args.release)
    except (OSError, ValueError, SyntaxError, csv.Error) as exc:
        print(f"Trace check failed: {exc}")
        return 1
    done = sum(r["status"].casefold() == "implemented" for r in requirements.values())
    passed = sum(c["execution_status"].casefold() in {"pass", "passed"} for c in cases.values())
    print(f"Requirements: {len(requirements)}; acceptance cases: {len(cases)}.")
    print(f"Recorded as implemented: {done}; cases recorded as passed: {passed}.")
    label = "Release trace check" if args.release else "Structural trace check"
    print(f"{label}: {len(errors)} error(s).")
    for error in errors:
        print(error)
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
