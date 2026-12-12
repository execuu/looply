"""Check static imports against the project's combined MVVM layer rules."""

import argparse
import ast
import sys
import tokenize
from importlib.util import resolve_name
from pathlib import Path

ALLOWED = {
    "views": {"viewmodels"},
    "viewmodels": {"services"},
    "services": {"data", "security"},
    "security": {"data", "services"},
    "data": set(),
}
ENTRY_POINTS = {"main", "host"}


def imported_modules(node: ast.AST, package: str):
    """Yield import paths, resolving relative imports without loading application code."""
    if isinstance(node, ast.Import):
        for alias in node.names:
            yield alias.name
    elif isinstance(node, ast.ImportFrom):
        module = node.module or ""
        if node.level:
            module = resolve_name("." * node.level + module, package)
        yield module
        for alias in node.names:
            yield f"{module}.{alias.name}"


def inspect_source(root: Path) -> tuple[int, list[str]]:
    """Return the number of inspected Python files and deterministic violation messages."""
    errors = []
    files = sorted(root.rglob("*.py")) if root.is_dir() else []
    if not files:
        return 0, [f"{root}: no Python sources found"]
    for path in files:
        relative = path.relative_to(root)
        origin = relative.parts[0]
        package = ".".join((root.name, *relative.parts[:-1]))
        try:
            with tokenize.open(path) as source:
                tree = ast.parse(source.read(), filename=str(path))
        except (OSError, SyntaxError, UnicodeError) as exc:
            errors.append(f"{relative}: cannot parse source: {exc}")
            continue
        if origin not in ALLOWED:
            continue
        for node in ast.walk(tree):
            if not isinstance(node, (ast.Import, ast.ImportFrom)):
                continue
            try:
                names = set(imported_modules(node, package))
            except ImportError as exc:
                errors.append(f"{relative}:{node.lineno}: invalid relative import: {exc}")
                continue
            targets = {s.removeprefix(root.name + ".").split(".")[0] for s in names}
            for target in sorted(targets):
                if target == origin:
                    continue
                if target in ENTRY_POINTS or (target in ALLOWED and target not in ALLOWED[origin]):
                    errors.append(f"{relative}:{node.lineno}: {origin} -> {target} is forbidden")
                elif target == "flet" and origin != "views":
                    errors.append(f"{relative}:{node.lineno}: Flet belongs in views or startup")
                elif target == "psycopg" and origin != "data":
                    errors.append(f"{relative}:{node.lineno}: PostgreSQL access belongs in data")
    return len(files), errors


def main(argv=None) -> int:
    """Check a source directory and return a nonzero exit status on violations."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="application source directory, usually src")
    args = parser.parse_args(argv)
    count, errors = inspect_source(args.source)
    print(f"Static layer check: {count} Python files; {len(errors)} violation(s).")
    for error in errors:
        print(error)
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
