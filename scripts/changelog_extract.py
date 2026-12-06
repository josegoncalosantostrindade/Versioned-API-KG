"""Read the LLM's extractions, check them against the KG and add them to it (O2).

Input:  data/changelog_units.jsonl, results/completions_cl.jsonl (from Colab)
Output: kg/<lib>.changelog.nt          the linked triples, as RDF
        results/changelog_triples.jsonl every triple with its verification status
        results/changelog_eval.json     the metrics below

Metrics (introspection is the reference):
  precision   of "removed" / "renamed_to" / "replaced_by" triples that can be checked
              (the release falls between two KG versions): confirmed / checked.
              strict: an unlinked name counts as wrong; linked: only linked names.
  recall      KG removals whose name appears in a unit the LLM read, and for which
              it extracted a removal or replacement of that same entity.
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from vakg.changelogs import link, parse_triples, removed_between, to_graph, verify, vkey  # noqa: E402

CHANGE = ("removed", "renamed_to", "replaced_by")


def prf(p: float, r: float) -> float:
    return 2 * p * r / (p + r) if p + r else 0.0


def main() -> None:
    units = {u["unit_id"]: u for u in map(json.loads, open(ROOT / "data" / "changelog_units.jsonl"))}
    answers = {a["example_id"]: a["answer"] for a in map(json.loads, open(ROOT / "results" / "completions_cl.jsonl"))}
    triples, parse_fail = [], Counter()
    for uid, u in units.items():
        got = parse_triples(answers.get(uid, ""))
        if got is None:
            parse_fail[u["library"]] += 1
            continue
        for t in got:
            path, param = link(u["library"], t["subject"])
            obj_path, obj_param = link(u["library"], t["object"]) if t["object"] else (None, None)
            if obj_param:      # a parameter replaced by another parameter: keep it as a name
                obj_path = None
            triples.append({**t, "unit_id": uid, "library": u["library"], "release": u["release"],
                            "text": u["text"], "path": path, "param": param, "object_path": obj_path,
                            "status": verify(u["library"], t, u["release"])})

    report = {}
    for lib in sorted({u["library"] for u in units.values()}):
        lt = [t for t in triples if t["library"] == lib]
        checked = [t for t in lt if t["relation"] in CHANGE and t["status"] != "unverifiable"]
        ok = sum(t["status"] == "confirmed" for t in checked)
        linked = [t for t in checked if t["status"] != "unlinked"]
        p_strict = ok / len(checked) if checked else 0.0
        p_linked = ok / len(linked) if linked else 0.0
        # recall: KG removals mentioned in the units the LLM saw
        lib_units = [u for u in units.values() if u["library"] == lib]
        # one gold item per removed name written as code in a unit of the right release
        gold: dict = defaultdict(set)
        for path, a, b in removed_between(lib):
            name = path.rsplit(".", 1)[-1]
            if any(vkey(a) < vkey(u["release"]) <= vkey(b) and name in u.get("codes", []) for u in lib_units):
                gold[name].add(path)
        found = {t["path"] for t in lt if t["relation"] in CHANGE and t["path"]}
        hit = sum(bool(paths & found) for paths in gold.values())
        recall = hit / len(gold) if gold else 0.0
        report[lib] = {"units": len(lib_units), "parse_failures": parse_fail[lib], "triples": len(lt),
                       "relations": dict(Counter(t["relation"] for t in lt)),
                       "status": dict(Counter(t["status"] for t in lt)),
                       "checked": len(checked), "confirmed": ok,
                       "precision_strict": round(p_strict, 3), "precision_linked": round(p_linked, 3),
                       "gold_removals_mentioned": len(gold), "recalled": hit, "recall": round(recall, 3),
                       "f1_strict": round(prf(p_strict, recall), 3)}
        g = to_graph(lib, lt)
        g.serialize(ROOT / "kg" / f"{lib}.changelog.nt", format="nt", encoding="utf-8")
        r = report[lib]
        print(f"{lib:13s} units={r['units']:3d} triples={r['triples']:3d} checked={r['checked']:3d} "
              f"P(strict)={r['precision_strict']:.2f} P(linked)={r['precision_linked']:.2f} "
              f"R={r['recall']:.2f} ({hit}/{len(gold)}) F1={r['f1_strict']:.2f}  -> kg/{lib}.changelog.nt ({len(g)} triples)")

    tot = defaultdict(int)
    for r in report.values():
        for k in ("units", "parse_failures", "triples", "checked", "confirmed", "gold_removals_mentioned", "recalled"):
            tot[k] += r[k]
    checked_linked = sum(1 for t in triples if t["relation"] in CHANGE and t["status"] in ("confirmed", "contradicted"))
    p = tot["confirmed"] / tot["checked"] if tot["checked"] else 0.0
    pl = tot["confirmed"] / checked_linked if checked_linked else 0.0
    rc = tot["recalled"] / tot["gold_removals_mentioned"] if tot["gold_removals_mentioned"] else 0.0
    report["ALL"] = {**tot, "precision_strict": round(p, 3), "precision_linked": round(pl, 3),
                     "recall": round(rc, 3), "f1_strict": round(prf(p, rc), 3),
                     "linked_subjects": round(sum(bool(t["path"]) for t in triples) / max(len(triples), 1), 3)}
    a = report["ALL"]
    print(f"\nALL  {a['triples']} triples from {a['units']} units ({a['parse_failures']} unparsable answers), "
          f"{a['linked_subjects']:.0%} of subjects linked to the KG")
    print(f"     precision {a['precision_strict']:.2f} (strict) / {a['precision_linked']:.2f} (linked only), "
          f"recall {a['recall']:.2f} ({a['recalled']}/{a['gold_removals_mentioned']}), F1 {a['f1_strict']:.2f}")
    with open(ROOT / "results" / "changelog_triples.jsonl", "w") as f:
        for t in triples:
            f.write(json.dumps(t) + "\n")
    json.dump(report, open(ROOT / "results" / "changelog_eval.json", "w"), indent=1)
    print("written results/changelog_eval.json, results/changelog_triples.jsonl")


if __name__ == "__main__":
    main()
