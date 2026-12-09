"""Write the prompts for the generation baselines.

    data/prompts_b0.jsonl   B0: the model alone
    data/prompts_b1.jsonl   B1: + documentation of the target version retrieved with BM25

One JSON line per problem of the subset: example_id, library, version, messages
(chat format), and for B1 the retrieved entries. B1 needs ``scripts/build_docs.py``.
The gold documentation links of the benchmark are *not* used: retrieval only sees the
task description and the starting code, as it would in practice.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from vakg.bm25 import BM25, tokenize  # noqa: E402
from vakg.prompts import messages  # noqa: E402


def load_rows() -> list[dict]:
    ids = set(json.load(open(ROOT / "data" / "subset.json"))["example_ids"])
    rows = [json.loads(l) for l in open(ROOT / "external/GitChameleonBenchmark/dataset/dataset.jsonl")]
    return sorted((r for r in rows if r["example_id"] in ids), key=lambda r: int(r["example_id"]))


class Corpus:
    """The documentation of one library version, indexed with BM25."""

    def __init__(self, library: str, version: str):
        path = ROOT / "docs_corpus" / library / f"{version}.jsonl"
        self.docs = [json.loads(l) for l in open(path)]
        # the path is repeated so that a match on the API name weighs more than one in the prose
        self.index = BM25([tokenize(f"{d['path']} {d['path']} {d['signature']} {d['doc']}") for d in self.docs])

    def retrieve(self, row: dict, k: int) -> list[dict]:
        query = tokenize(row["problem"] + "\n" + row["starting_code"])
        return [{**self.docs[i], "score": round(score, 3)} for i, score in self.index.top(query, k)]


def change_items(library: str, version: str) -> list[tuple[str, str]]:
    """(path, sentence) for every API change of ``library`` in the KG, phrased for ``version``."""
    from vakg.checker import VersionView
    from vakg.report import change_notes
    view = VersionView(library, version)
    items = []
    for path, changes in view.idx.get("changes", {}).items():
        for param in {c.get("param") for c in changes}:
            for note in change_notes(view, path, param):
                items.append((path, note))
    return items


def write_b2(rows: list[dict], base, k: int) -> None:
    """B2, InsertPrompt-style (Wang et al., ICSE 2025): before generation, the prompt lists the
    API changes of the target library, from the release notes in the KG, that BM25 finds closest
    to the task. Unlike Wang et al.'s hand-written list, these come from the LLM extraction (O2)."""
    records, empty = [], 0
    cache: dict = {}
    for r in rows:
        key = (r["library"], r["version"])
        if key not in cache:
            items = change_items(*key)
            cache[key] = (items, BM25([tokenize(f"{p} {p} {t}") for p, t in items]) if items else None)
        items, index = cache[key]
        query = tokenize(r["problem"] + "\n" + r["starting_code"])
        picked = [items[i][1] for i, _ in index.top(query, k)] if index else []
        empty += not picked
        records.append({**base(r), "run": "b2", "messages": messages(r, changes=picked), "changes": picked})
    write("b2", records)
    if empty:
        print(f"  {empty} prompts without any change (no release notes in the KG for that library)")


def verified_items(library: str, version: str) -> list[tuple[str, str, str]]:
    """(path, name, sentence) for the API changes that introspection confirms (B2v)."""
    from vakg.checker import VersionView
    from vakg.report import change_notes
    view = VersionView(library, version)
    items = []
    for path, changes in view.idx.get("changes", {}).items():
        for param in {c.get("param") for c in changes}:
            for note in change_notes(view, path, param, confirmed_only=True):
                items.append((path, param or path.rsplit(".", 1)[-1], note))
    return items


def mentioned(name: str, path: str, text: str) -> bool:
    """Is the API used in the text as code: ``.name``, ``name(``, ``name=`` or its full path?"""
    if len(name) < 3:
        return False
    return bool(re.search(rf"(\.{re.escape(name)}\b|\b{re.escape(name)}\s*[(=])", text)) or path in text


def write_b2v(rows: list[dict], base, k: int) -> None:
    """B2v, B2 with only the changes that (1) introspection confirms, (2) name their replacement as
    an API, and (3) are about an API that the task or the starting code mentions. B2 put the top-5
    BM25 changes in every prompt, and the unverified ones misled the model (it lost 14 problems
    and gained 8 against B0). Problems left without any change have exactly the B0 prompt, so
    they are not written: run_eval --fill-from b0."""
    records, cache = [], {}
    for r in rows:
        key = (r["library"], r["version"])
        if key not in cache:
            cache[key] = verified_items(*key)
        text = r["problem"] + "\n" + r["starting_code"]
        picked = list(dict.fromkeys(note for path, name, note in cache[key] if mentioned(name, path, text)))[:k]
        if picked:
            records.append({**base(r), "run": "b2v", "messages": messages(r, changes=picked), "changes": picked})
    write("b2v", records)
    print(f"  {len(rows) - len(records)} problems without a verified change mentioned in the task (same prompt as B0)")


def write(name: str, records: list[dict]) -> None:
    out = ROOT / "data" / f"prompts_{name}.jsonl"
    with open(out, "w") as f:
        for rec in records:
            f.write(json.dumps(rec) + "\n")
    chars = sum(len(m["content"]) for r in records for m in r["messages"]) / len(records)
    print(f"{out.relative_to(ROOT)}: {len(records)} prompts, {chars:.0f} characters on average")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--top-k", type=int, default=3, help="documentation entries per prompt (B1)")
    ap.add_argument("--top-k-changes", type=int, default=5, help="release-note changes per prompt (B2)")
    ap.add_argument("--only", choices=["b0", "b1", "b2", "b2v"],
                    help="write only this baseline (b2 is never written by default: it needs the release notes in the KG)")
    args = ap.parse_args()
    rows = load_rows()
    base = lambda r: {"example_id": r["example_id"], "library": r["library"], "version": r["version"]}  # noqa: E731

    if args.only == "b2":
        write_b2(rows, base, args.top_k_changes)
        return
    if args.only == "b2v":
        write_b2v(rows, base, args.top_k_changes)
        return
    if args.only != "b1":
        write("b0", [{**base(r), "run": "b0", "messages": messages(r)} for r in rows])
    if args.only == "b0":
        return

    corpora: dict = {}
    records, hits, with_name = [], 0, 0
    for r in rows:
        key = (r["library"], r["version"])
        if key not in corpora:
            try:
                corpora[key] = Corpus(*key)
            except FileNotFoundError:
                sys.exit(f"no documentation for {key[0]} {key[1]}: run scripts/build_docs.py first")
        docs = corpora[key].retrieve(r, args.top_k)
        # diagnostic only: did retrieval find the API the reference solution is about?
        target = (r.get("name_of_class_or_func") or "").split(".")[-1].strip()
        if target:
            with_name += 1
            hits += any(d["path"].split(".")[-1] == target for d in docs)
        records.append({**base(r), "run": "b1", "messages": messages(r, docs),
                        "retrieved": [{"path": d["path"], "score": d["score"]} for d in docs]})
    write("b1", records)
    if with_name:
        print(f"retrieval diagnostic: the target API is in the top {args.top_k} for "
              f"{hits}/{with_name} problems that name one")


if __name__ == "__main__":
    main()
