"""Regression checks for the replacement course evidence tools."""

import csv

import pytest

from tools import check_layers, pm_toolkit, trace_check


def test_layer_check_resolves_imports_without_loading_modules(tmp_path):
    """Report root-qualified and relative violations and harmless same-layer imports correctly."""
    root = tmp_path / "src"
    (root / "views").mkdir(parents=True)
    (root / "views" / "example.py").write_text(
        "from .. import data\nfrom src.security import example\nfrom . import helper\n"
        "from viewmodels import model\nfrom app_info import VERSION\n",
        encoding="utf-8",
    )
    (root / "viewmodels").mkdir()
    (root / "viewmodels" / "example.py").write_text("import flet\n", encoding="utf-8")
    count, errors = check_layers.inspect_source(root)
    assert count == 2
    assert len(errors) == 3
    assert any("views -> data" in e for e in errors)
    assert any("views -> security" in e for e in errors)
    assert any("Flet belongs in views" in e for e in errors)
    assert check_layers.inspect_source(tmp_path / "missing")[1]


def write_table(path, fields, rows):
    """Create an isolated CSV using the production schema."""
    with path.open("w", newline="", encoding="utf-8") as dest:
        writer = csv.DictWriter(dest, fieldnames=sorted(fields))
        writer.writeheader()
        writer.writerows(rows)


def test_trace_checker_rejects_missing_links_and_does_not_claim_acceptance(tmp_path):
    """Planning links can be correct while release evidence is pending."""
    a = tmp_path / "requirements.csv"
    b = tmp_path / "cases.csv"
    req = {f: "pending" for f in trace_check.REQ_FIELDS}
    req.update(id="R1", test_id="T1", method="Test", code="src/features.py", status="Planned")
    case = {f: "pending" for f in trace_check.CASE_FIELDS}
    case.update(test_id="T1", requirement_id="R1", verification_method="Test")
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "features.py").touch()
    write_table(a, trace_check.REQ_FIELDS, [req])
    write_table(b, trace_check.CASE_FIELDS, [case])
    args = [str(a), str(b), "--root", str(tmp_path)]
    assert trace_check.main(args) == 0
    assert trace_check.main([*args, "--release"]) == 1
    req["status"] = "Implemented"
    case["execution_status"] = "Passed"
    write_table(a, trace_check.REQ_FIELDS, [req])
    write_table(b, trace_check.CASE_FIELDS, [case])
    assert trace_check.main([*args, "--release"]) == 0
    case["requirement_id"] = "R2"
    write_table(b, trace_check.CASE_FIELDS, [case])
    assert trace_check.main(args) == 1
    write_table(a, trace_check.REQ_FIELDS, [req, req])
    with pytest.raises(ValueError, match="duplicate R1"):
        trace_check.read_table(a, trace_check.REQ_FIELDS, "id")


def test_pm_calculations_and_invalid_inputs():
    """Compute the documented estimates and reject impossible ratings and time bounds."""
    assert pm_toolkit.pert(2, 4, 8) == pytest.approx((26 / 6, 1))
    assert pm_toolkit.risk(4, 5) == 20
    assert pm_toolkit.function_points([("EI", "low", "2"), ("ILF", "high", "1")]) == 21
    with pytest.raises(ValueError):
        pm_toolkit.pert(5, 4, 8)
    with pytest.raises(ValueError):
        pm_toolkit.risk(0, 3)
    with pytest.raises(ValueError):
        pm_toolkit.function_points([("unclassified", "low", "1")])
