"""What the knowledge graph says about a piece of code (objective O3).

``kg_report`` turns the checker's findings into a short text for the LLM: the names
and parameters that do not exist in the target version, with the versions where they
do exist, similar names that do exist, and, when the release notes were added to the
KG (O2), the documented replacement. It also lists the signatures, in the target
version, of the library functions the code calls, so the model can check its keyword
arguments. ``use_changes=False`` leaves the release notes out (ablation).
"""
from __future__ import annotations

import re

from packaging.version import InvalidVersion, Version

from .checker import VersionView, analyse_code


def _v(s: str) -> Version:
    try:
        return Version(s)
    except InvalidVersion:
        return Version("0")


def _exists(view: VersionView, name: str) -> bool:
    m = re.match(r"^(.*)\((\w+)\)$", name)
    if m:
        return m.group(2) in view.params(view.canonical(m.group(1)))[0]
    return view.kind(view.canonical(name)) is not None


_API_NAME = re.compile(r"[A-Za-z_][\w.]*(\(\w+=?\))?")


def change_notes(view: VersionView, path: str, param: str | None = None,
                 confirmed_only: bool = False) -> list[str]:
    """Release-note facts about ``path`` (or one of its parameters), phrased for the target version.

    ``confirmed_only`` keeps only the changes that introspection confirms and whose replacement,
    if any, is written as an API name (not as a call with values, as the LLM sometimes writes it).
    """
    lib, target = view.idx["library"], view.version
    notes = []
    for c in view.idx.get("changes", {}).get(path, []):
        if c["status"] == "contradicted" or not c.get("usable", True) or (c.get("param") or None) != param:
            continue
        if confirmed_only and (c["status"] != "confirmed"
                               or (c.get("replacement") and not _API_NAME.fullmatch(c["replacement"]))):
            continue
        rel, rep, kind = c["release"], c.get("replacement"), c["type"]
        what = f"`{path}({param}=)`" if param else f"`{path}`"
        before = _v(rel) <= _v(target)
        if kind == "deprecated":
            text = (f"{what} is deprecated since {lib} {rel}" if before
                    else f"{what} is fine in {target} (deprecated only in {rel})")
        elif kind == "removed":
            text = (f"{what} was removed in {lib} {rel}" if before
                    else f"{what} still exists in {target} (removed only in {rel})")
        elif rep:
            text = (f"since {lib} {rel}, {what} is replaced by `{rep}`" if before
                    else f"in {target} use {what}; `{rep}` replaces it only from {rel}")
        else:
            continue
        if rep and kind in ("deprecated", "removed"):
            text += f"; the release notes name `{rep}` instead"
        if rep:
            text += f" (`{rep}` {'exists' if _exists(view, rep) else 'does not exist'} in {target})"
        note = text[0].upper() + text[1:] + "."
        if note not in notes:
            notes.append(note)
    return notes


def signature(view: VersionView, path: str) -> str:
    names, var_kw = view.params(path)
    if not names and not var_kw:
        return f"`{path}`"
    args = sorted(names) + (["**kwargs"] if var_kw else [])
    return f"`{path}({', '.join(args)})`"


def kg_report(code: str, library: str, version: str, use_changes: bool = True,
              max_calls: int = 12, mark_severity: bool = False) -> tuple[str, int]:
    """(report text, number of problems found).

    ``mark_severity`` labels each problem: an *error* has evidence in the KG (the name exists in
    other versions, or the API has no such parameter); an *uncertain* one was never seen in any
    version, which may only mean that introspection cannot see it (instance attributes, deep
    submodules)."""
    head = f"Knowledge-graph check of your code against {library} {version}:"
    try:
        issues, used = analyse_code(code, library, version)
    except SyntaxError as exc:
        return f"{head}\n- The code does not parse: {exc.msg} (line {exc.lineno}).", 1
    view = VersionView(library, version)
    if not use_changes:
        view.idx = {**view.idx, "changes": {}}
    lines = [head]
    ordered = [i for i in issues if i.severity == "error"] + [i for i in issues if i.severity != "error"]
    for i in ordered:
        label = (" (error)" if i.severity == "error" else " (uncertain: the KG may just not list it)") \
            if mark_severity else ""
        line = f"- line {i.line}{label}: {i.message}"
        if i.suggestions:
            line += f" Similar names that exist in {version}: {', '.join(i.suggestions)}."
        path, param = i.symbol, None
        if path.endswith("=)"):
            path, param = path[:-2].split("(", 1)
            line += f" Its signature in {version}: {signature(view, path)}."
        for n in change_notes(view, path, param):
            line += " " + n
        lines.append(line)
    if not issues:
        lines.append(f"- No name or parameter used by the code is missing from {library} {version}.")
    flagged = {i.symbol.split("(")[0] for i in issues}
    calls = [p for p in used if p not in flagged][:max_calls]
    if calls:
        lines.append(f"Signatures in {library} {version} of the functions your code calls:")
        for p in calls:
            notes = " ".join(change_notes(view, p))
            lines.append(f"- {signature(view, p)}" + (f" Note: {notes}" if notes else ""))
    return "\n".join(lines), len(issues)
