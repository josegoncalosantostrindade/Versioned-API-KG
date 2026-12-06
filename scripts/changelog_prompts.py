"""Download the release notes and write the extraction prompts (objective O2).

    data/changelogs/<lib>/<file>      the release notes, as published
    data/changelog_units.jsonl        the units that state an API change
    data/prompts_cl.jsonl             one extraction prompt per unit (run it in Colab, RUNS = ["cl"])

Downloaded files are kept, so a second run works offline (--refresh downloads again).
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from vakg.changelogs import RAW, SOURCES, candidate_units, extraction_messages  # noqa: E402


def fetch(library: str, label: str, path: str, refresh: bool) -> str | None:
    out = ROOT / "data" / "changelogs" / library / path.rsplit("/", 1)[-1]
    if out.exists() and not refresh:
        return out.read_text(encoding="utf-8")
    try:
        with urllib.request.urlopen(RAW + path, timeout=30) as r:
            text = r.read().decode("utf-8")
    except Exception as exc:  # noqa: BLE001
        print(f"  could not download {path}: {exc}")
        return None
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    return text


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--per-library", type=int, default=100, help="maximum units per library")
    ap.add_argument("--refresh", action="store_true")
    args = ap.parse_args()
    units = []
    for lib, sources in SOURCES.items():
        files = {}
        for label, path in sources:
            text = fetch(lib, label, path, args.refresh)
            if text:
                files[label] = text
        found = candidate_units(lib, files, args.per_library)
        print(f"{lib:13s} {len(files)}/{len(sources)} files  {len(found):3d} units "
              f"({sum(u['strong'] for u in found)} on removals or replacements)")
        units += found
    for i, u in enumerate(units):
        u["unit_id"] = f"cl{i:04d}"
    with open(ROOT / "data" / "changelog_units.jsonl", "w") as f:
        for u in units:
            f.write(json.dumps(u) + "\n")
    with open(ROOT / "data" / "prompts_cl.jsonl", "w") as f:
        for u in units:
            f.write(json.dumps({"example_id": u["unit_id"], "library": u["library"], "version": u["release"],
                                "run": "cl", "messages": extraction_messages(u)}) + "\n")
    print(f"data/prompts_cl.jsonl: {len(units)} prompts")


if __name__ == "__main__":
    main()
