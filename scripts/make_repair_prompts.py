"""Write the prompts of B3: consult the KG after generation and let the model correct (O3).

For each problem, the B0 answer is checked against the KG (``vakg.report``) and the model
gets a second turn: its own answer plus the KG's report.

    data/prompts_b3.jsonl       report with the release-note changes (all 141 problems)
    data/prompts_b3nocl.jsonl   ablation without release notes; only the problems whose
                                report changes (for the rest the prompt, and therefore the
                                greedy answer, is the same as in B3: run_eval --fill-from b3)

With ``--strict`` it writes instead

    data/prompts_b3r.jsonl      B3r: only the problems whose report shows a problem, with each
                                problem marked (error) or (uncertain) and a firmer instruction to
                                rewrite the erroneous lines. For the problems without any, B3 already
                                returned the B0 code unchanged (123/123): run_eval --fill-from b3
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from make_prompts import load_rows  # noqa: E402
from vakg.prompts import extract_code, repair_messages  # noqa: E402
from vakg.report import kg_report  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base", default="b0", help="answers to correct: results/completions_<base>.jsonl")
    ap.add_argument("--strict", action="store_true", help="write B3r (see above) instead of B3 and B3nocl")
    args = ap.parse_args()
    rows = {r["example_id"]: r for r in load_rows()}
    answers = {a["example_id"]: a["answer"] for a in map(json.loads, open(ROOT / "results" / f"completions_{args.base}.jsonl"))}
    if args.strict:
        write_strict(rows, answers)
        return
    b3, nocl, with_problems = [], [], 0
    for i, r in rows.items():
        answer = answers.get(i, "")
        code = extract_code(answer, r["starting_code"])
        report, n = kg_report(code, r["library"], r["version"], use_changes=True)
        report_nocl, _ = kg_report(code, r["library"], r["version"], use_changes=False)
        with_problems += n > 0
        base = {"example_id": i, "library": r["library"], "version": r["version"]}
        b3.append({**base, "run": "b3", "messages": repair_messages(r, answer, report), "report": report, "problems": n})
        if report_nocl != report:
            nocl.append({**base, "run": "b3nocl", "messages": repair_messages(r, answer, report_nocl),
                         "report": report_nocl, "problems": n})
    for name, recs in (("b3", b3), ("b3nocl", nocl)):
        with open(ROOT / "data" / f"prompts_{name}.jsonl", "w") as f:
            for rec in recs:
                f.write(json.dumps(rec) + "\n")
        print(f"data/prompts_{name}.jsonl: {len(recs)} prompts")
    print(f"{with_problems} of {len(b3)} reports show at least one problem; "
          f"{len(nocl)} change when the release notes are left out")


def write_strict(rows: dict, answers: dict) -> None:
    recs = []
    for i, r in rows.items():
        answer = answers.get(i, "")
        code = extract_code(answer, r["starting_code"])
        report, n = kg_report(code, r["library"], r["version"], use_changes=True, mark_severity=True)
        if n:
            recs.append({"example_id": i, "library": r["library"], "version": r["version"], "run": "b3r",
                         "messages": repair_messages(r, answer, report, strict=True), "report": report,
                         "problems": n, "errors": report.count("(error)")})
    with open(ROOT / "data" / "prompts_b3r.jsonl", "w") as f:
        for rec in recs:
            f.write(json.dumps(rec) + "\n")
    print(f"data/prompts_b3r.jsonl: {len(recs)} prompts "
          f"({sum(r['errors'] > 0 for r in recs)} with at least one certain error)")


if __name__ == "__main__":
    main()
