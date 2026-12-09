"""Tests for checkpoint 2: release notes (O2), KG report (O3) and calibration (O4)."""
import importlib.util
import sys
from pathlib import Path

import pytest

from vakg.changelogs import clean, parse_triples, split_units

ROOT = Path(__file__).resolve().parents[1]
KG = ROOT / "kg"
needs_kg = pytest.mark.skipif(not (KG / "numpy.nt").exists(), reason="KG not built")


def test_clean_keeps_api_names_and_drops_markup():
    raw = ":func:`~numpy.cumproduct` is deprecated, use ``np.cumprod`` instead (:pr:`123`) |Fix|"
    assert clean(raw) == "numpy.cumproduct is deprecated, use np.cumprod instead ()"


def test_flask_sections_set_the_release():
    text = "Version 2.2.0\n-------------\n\n-   ``send_file`` old names removed.\n\nVersion 2.1.0\n-------------\n\n-   Something else.\n"
    assert split_units(text, "?") == [("2.2.0", "``send_file`` old names removed."), ("2.1.0", "Something else.")]


def test_parse_triples_accepts_fenced_json_and_rejects_garbage():
    ans = '```json\n[{"subject": "numpy.cumproduct", "relation": "replaced_by", "object": "numpy.cumprod"},' \
          ' {"subject": "x", "relation": "unknown"}]\n```'
    assert parse_triples(ans) == [{"subject": "numpy.cumproduct", "relation": "replaced_by", "object": "numpy.cumprod"}]
    assert parse_triples("I cannot do that") is None
    assert parse_triples("[]") == []


@needs_kg
def test_linking_follows_inheritance_and_short_names():
    from vakg.changelogs import link
    assert link("numpy", "np.cumproduct") == ("numpy.cumproduct", None)
    path, _ = link("pandas", "pandas.Series.is_monotonic")
    assert path is not None and path.endswith(".is_monotonic") and "Index." not in path.split("core")[0]
    assert link("flask", "flask.send_file(attachment_filename)") == ("flask.send_file", "attachment_filename")


@needs_kg
def test_verify_a_removal_against_introspection():
    from vakg.changelogs import verify
    t = {"subject": "pandas.DataFrame.append", "relation": "removed", "object": None}
    assert verify("pandas", t, "2.0.0") == "confirmed"
    assert verify("pandas", t, "1.5.0") == "contradicted"   # it still existed in 1.5


@needs_kg
def test_report_names_the_missing_parameter_and_the_signature():
    from vakg.report import kg_report
    code = "import numpy as np\ndef f(a: np.ndarray):\n    return np.cumprod(a, method='x') + np.prod(a)\n"
    text, n = kg_report(code, "numpy", "1.25.0")
    assert n == 1 and "has no parameter `method`" in text
    assert "`numpy.prod(a, axis, dtype, initial, keepdims, out, where)`" in text


def _uncertainty():
    pytest.importorskip("sklearn")
    spec = importlib.util.spec_from_file_location("uncertainty", ROOT / "scripts" / "uncertainty.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["uncertainty"] = mod
    spec.loader.exec_module(mod)
    return mod


def test_ece_is_zero_when_confidence_matches_accuracy():
    import numpy as np
    u = _uncertainty()
    p = np.array([0.25] * 4 + [0.75] * 4)
    y = np.array([1, 0, 0, 0, 1, 1, 1, 0])
    assert u.ece(p, y) == pytest.approx(0.0)
    assert u.ece(np.ones(4), np.zeros(4)) == pytest.approx(1.0)


def test_code_span_keeps_only_the_tokens_of_the_code_block():
    u = _uncertainty()
    tokens = ["Here", ":\n", "```", "python", "\n", "x", " =", " 1", "\n", "```", " done"]
    i, j = u.code_span(tokens)
    assert "".join(tokens[i:j]) == "x = 1\n"


@needs_kg
def test_signature_without_named_parameters_has_no_leading_comma():
    from vakg.checker import VersionView
    from vakg.report import signature
    assert signature(VersionView("flask", "3.0.0"), "flask.jsonify") == "`flask.jsonify(**kwargs)`"


@needs_kg
def test_strict_report_marks_certain_and_uncertain_problems():
    from vakg.report import kg_report
    code = "import flask\napp = flask.Flask('a')\nx = flask.safe_join('a', 'b')\ny = app.config\n"
    text, n = kg_report(code, "flask", "3.0.0", mark_severity=True)
    assert n == 2
    assert "(error): `flask.safe_join` does not exist" in text
    assert "(uncertain: the KG may just not list it): `flask.Flask.config`" in text


def test_b2v_only_keeps_apis_used_as_code():
    sys.path.insert(0, str(ROOT / "scripts"))
    from make_prompts import mentioned
    assert mentioned("find_common_type", "numpy.find_common_type", "def find_common_type(a, b):")
    assert mentioned("product", "numpy.product", "return np.product(a)")
    assert not mentioned("values", "pandas.DataFrame.values", "Return the values of the column")
    assert not mentioned("np", "numpy.np", "np.zeros(3)")


def test_strict_repair_prompt_names_the_version():
    from vakg.prompts import repair_messages
    row = {"library": "flask", "version": "3.0.0", "python_version": "3.10", "problem": "p",
           "starting_code": "import flask\n"}
    msgs = repair_messages(row, "```python\nx\n```", "REPORT", strict=True)
    assert [m["role"] for m in msgs] == ["system", "user", "assistant", "user"]
    assert msgs[-1]["content"].startswith("REPORT") and "in flask 3.0.0 that code fails" in msgs[-1]["content"]
