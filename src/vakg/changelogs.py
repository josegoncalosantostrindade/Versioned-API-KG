"""Release notes as a second knowledge source (objective O2).

Pipeline:
  1. ``fetch``: download the official release notes that cover the versions of the
     subset (GitHub raw files, one per release; Flask keeps one CHANGES file).
  2. ``units``: split them into paragraphs / bullets, remove reST/Markdown markup and
     keep the ones that talk about an API change (removed, deprecated, renamed...).
  3. the LLM turns each unit into triples (subject, relation, object) - see
     ``extraction_messages``; this runs in the Colab notebook.
  4. ``link`` maps the names the LLM wrote to entities of the KG, and ``verify`` checks
     each triple against introspection: a "removed" triple is confirmed when the KG has
     the entity before the release and not after it.
  5. ``to_graph`` writes the linked triples as RDF (``kg/<lib>.changelog.nt``), one
     ``vakg:APIChange`` node per triple (an n-ary relation) plus the shortcut
     ``X vakg:replacedBy Y``.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from packaging.version import InvalidVersion, Version

ROOT = Path(__file__).resolve().parents[2]
RAW = "https://raw.githubusercontent.com/"
IMPORT_NAMES = {"scikit-learn": "sklearn"}
SHORT = {"np": "numpy", "sp": "scipy", "pd": "pandas", "nx": "networkx", "sym": "sympy"}
RELATIONS = ("removed", "deprecated", "renamed_to", "replaced_by")

# release notes between the oldest and the newest version of each library in the subset
SOURCES = {
    "numpy": [(v, f"numpy/numpy/main/doc/source/release/{v}-notes.rst")
              for v in ("1.22.0", "1.23.0", "1.24.0", "1.25.0")],
    "scipy": [(v, f"scipy/scipy/main/doc/source/release/{v}-notes.rst")
              for v in ("1.8.0", "1.9.0", "1.10.0", "1.11.0")],
    "scikit-learn": [(v, f"scikit-learn/scikit-learn/main/doc/whats_new/v{v}.rst") for v in ("1.2", "1.3")],
    "networkx": [(v, f"networkx/networkx/main/doc/release/release_{v}.rst") for v in ("2.5", "2.6", "2.7", "2.8")],
    "pandas": [("1.5.0", "pandas-dev/pandas/main/doc/source/whatsnew/v1.5.0.rst"),
               ("1.5.1", "pandas-dev/pandas/main/doc/source/whatsnew/v1.5.1.rst"),
               ("2.0.0", "pandas-dev/pandas/main/doc/source/whatsnew/v2.0.0.rst")],
    # the 1.13 notes are not published as a raw wiki file, so sympy stops at 1.12
    "sympy": [(v, f"wiki/sympy/sympy/Release-Notes-for-{v}.md") for v in ("1.10", "1.11", "1.12")],
    # one file for all versions: sections "Version X.Y.Z"; keep 2.0.0 < X <= 3.0.0
    "flask": [("sections:2.0.0:3.0.0", "pallets/flask/main/CHANGES.rst")],
}

KEY = re.compile(r"\b(remov\w*|deprecat\w*|renam\w*|replac\w*|instead|no longer|moved to|expired)\b", re.I)
STRONG = re.compile(r"\b(remov\w*|renam\w*|replac\w*|instead|expired)\b", re.I)
BULLET = re.compile(r"^\s*([-*+•]|\d+\.)\s+")
UNDERLINE = re.compile(r"^[=\-~^\"'`#*+]{3,}\s*$")
SECTION = re.compile(r"^Version\s+(\d[\w.]*)")
NOISE = re.compile(r"^(#\d+\s*<|\(?(BUG|MAINT|DOC|TST|CI|BLD|ENH|DEV|REL|STY)\b|Bug in\b|Fixed (a )?(bug|regression)\b|Fix(es)? (a )?(bug|regression)\b)", re.I)


def vkey(v: str) -> Version:
    try:
        return Version(v)
    except InvalidVersion:
        return Version("0")


# -- 2. units -----------------------------------------------------------------------
def clean(text: str) -> str:
    """Remove reST / Markdown markup but keep the names of the APIs."""
    text = re.sub(r":(?:pr|issue|user|gh|ghissue|commit|ref|doc):`[^`]*`", "", text)
    text = re.sub(r"\|\w+\|", "", text)                                   # sklearn badges |Fix|
    text = re.sub(r":[\w:]+:`~?([^`<]*?)\s*(?:<~?([^>]+)>)?`",
                  lambda m: (m.group(2) or m.group(1)).strip(), text)     # :func:`~numpy.foo`
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)                  # [text](url)
    text = re.sub(r"\[?#\d+\s*<https?://[^>]+>_?\]?:?", "", text)            # [#5143 <url>] PR links
    text = re.sub(r"<https?://[^>]+>_?", "", text)
    text = re.sub(r"^\s*\[_?\]\s*", "", text)
    text = re.sub(r"`+([^`]+?)`+_?", r"\1", text)                          # ``x`` and `x`
    return re.sub(r"\s+", " ", text).strip()


def split_units(text: str, default_version: str) -> list[tuple[str, str]]:
    """Paragraphs and bullets as (version, raw text). Flask sections set the version."""
    units, cur, version = [], [], default_version

    def flush():
        if cur:
            units.append((version, " ".join(cur)))
            cur.clear()

    for line in text.splitlines():
        s = line.strip()
        sec = SECTION.match(s)
        if sec:
            flush()
            version = sec.group(1)
            continue
        if not s or UNDERLINE.match(s) or s.startswith("#"):
            flush()
            continue
        if BULLET.match(line):
            flush()
            s = BULLET.sub("", line).strip()
        cur.append(s)
    flush()
    return units


def candidate_units(library: str, files: dict[str, str], per_library: int = 100) -> list[dict]:
    """Units that state an API change; strong signals (removed / replaced) first."""
    out = []
    for label, text in files.items():
        lo = hi = None
        if label.startswith("sections:"):
            _, lo, hi = label.split(":")
        for version, raw in split_units(text, label):
            if lo and not (vkey(lo) < vkey(version) <= vkey(hi)):
                continue
            txt = clean(raw)
            if "`" not in raw or not KEY.search(txt) or not 30 <= len(txt) <= 800:
                continue
            if NOISE.match(raw.strip()) or NOISE.match(txt) or re.match(r"^`?#\d+", raw.strip()):
                continue   # lists of pull requests / bug fixes, not API changes
            codes = sorted({w for c in re.findall(r"`+~?([^`]+?)`+", raw)
                            for w in re.findall(r"[A-Za-z_]\w*", c.split("<")[0])})
            out.append({"library": library, "release": version, "text": txt, "codes": codes,
                        "strong": bool(STRONG.search(txt))})
    # strong signals first, then take the releases in turn so that none is crowded out
    seen, by_release = set(), {}
    for u in sorted(out, key=lambda u: not u["strong"]):   # stable: keeps file order inside
        if u["text"] not in seen:
            seen.add(u["text"])
            by_release.setdefault(u["release"], []).append(u)
    queues, picked = list(by_release.values()), []
    while queues and len(picked) < per_library:
        for q in list(queues):
            if q and len(picked) < per_library:
                picked.append(q.pop(0))
            if not q:
                queues.remove(q)
    return sorted(picked, key=lambda u: vkey(u["release"]))


# -- 3. prompts and parsing ------------------------------------------------------------
def extraction_messages(unit: dict) -> list[dict]:
    imp = IMPORT_NAMES.get(unit["library"], unit["library"])
    user = (f"Library: {unit['library']} (imported as `{imp}`), release {unit['release']}.\n"
            f"Release note:\n\"\"\"{unit['text']}\"\"\"\n\n"
            "List every public API change this note states, as a JSON array of objects with keys:\n"
            f"- \"subject\": the full dotted name of the function, class, method or parameter that changed, "
            f"starting with `{imp}.` (for a parameter write `{imp}.function(parameter)`);\n"
            "- \"relation\": one of \"removed\", \"deprecated\", \"renamed_to\", \"replaced_by\";\n"
            "- \"object\": the full dotted name of the new API for \"renamed_to\" and \"replaced_by\", otherwise null.\n"
            "Return [] if the note states no such change. Answer with the JSON array only.")
    return [{"role": "system", "content": "You extract structured facts from software release notes. "
                                          "Answer only with JSON."},
            {"role": "user", "content": user}]


def parse_triples(answer: str) -> list[dict] | None:
    """The JSON array in a model answer; None if it cannot be parsed."""
    start, end = answer.find("["), answer.rfind("]")
    if start < 0 or end < start:
        return None
    try:
        data = json.loads(answer[start:end + 1])
    except json.JSONDecodeError:
        return None
    triples = []
    for t in data if isinstance(data, list) else []:
        if isinstance(t, dict) and isinstance(t.get("subject"), str) and t.get("relation") in RELATIONS:
            obj = t.get("object")
            triples.append({"subject": t["subject"], "relation": t["relation"],
                            "object": obj if isinstance(obj, str) and obj.strip() else None})
    return triples


# -- 4. linking and verification --------------------------------------------------------
@lru_cache(maxsize=None)
def _by_tail(library: str) -> dict:
    from .query import load_index
    tails: dict = {}
    for path in load_index(library)["entities"]:
        parts = path.split(".")
        for k in (1, 2, 3):
            if len(parts) > k:
                tails.setdefault(".".join(parts[-k:]), []).append(path)
    return tails


def link(library: str, name: str) -> tuple[str | None, str | None]:
    """Map a name written by the LLM to (KG path, parameter) - (None, None) if not found."""
    from .query import load_index
    idx = load_index(library)
    imp = IMPORT_NAMES.get(library, library)
    name = name.strip().strip("`'\" ").rstrip(".,;:").replace("~", "")
    param = None
    m = re.match(r"^(.*?)\((\w+)(?:=.*)?\)$", name)
    if m:
        name, param = m.group(1), m.group(2)
    name = re.sub(r"\(\)$", "", name)
    head = name.split(".")[0]
    if head in SHORT and SHORT[head] == imp:
        name = imp + name[len(head):]
    if name != imp and not name.startswith(imp + "."):
        name = f"{imp}.{name}"
    ents = idx["entities"]
    found = _resolve(library, name)
    return (found, param) if found else (None, param)


def _resolve(library: str, name: str) -> str | None:
    from .query import load_index
    idx = load_index(library)
    imp = IMPORT_NAMES.get(library, library)
    ents, alias = idx["entities"], idx["alias"]
    if name in ents:
        return name
    h, _, t = name.rpartition(".")
    for cand in (alias.get(name), f"{alias[h]}.{t}" if h in alias else None):
        if cand and cand in ents:
            return cand
    # Class.member: follow rdfs:subClassOf (e.g. Series.is_monotonic is defined on a base class)
    if h and h != imp:
        parent = _resolve(library, h)
        if parent and ents.get(parent, {}).get("kind") == "class":
            todo, seen = [parent], set()
            while todo:
                c = todo.pop(0)
                if c in seen:
                    continue
                seen.add(c)
                if f"{c}.{t}" in ents:
                    return f"{c}.{t}"
                todo += idx["superclasses"].get(c, [])
            return None
    # a shorter public path: numpy.lib.foo written as numpy.foo, or the reverse
    parts = name[len(imp) + 1:].split(".")
    for k in range(min(3, len(parts)), 0, -1):
        if k == 1 and len(parts) > 1:
            break                     # never link Class.member by the member name alone
        key = ".".join(parts[-k:])
        if key in _by_tail(library):
            return min(_by_tail(library)[key], key=lambda p: (len(p), p))
    return None


def present(library: str, path: str, param: str | None, version: str) -> bool:
    from .query import load_index
    idx = load_index(library)
    if param:
        return version in idx["params"].get(path, {}).get(param, [])
    return version in idx["entities"].get(path, {}).get("versions", [])


def verify(library: str, triple: dict, release: str) -> str:
    """'confirmed' | 'contradicted' | 'unverifiable' | 'unlinked', against introspection."""
    from .query import load_index
    kv = load_index(library)["versions"]
    before = [v for v in kv if vkey(v) < vkey(release)]
    after = [v for v in kv if vkey(v) >= vkey(release)]
    path, param = link(library, triple["subject"])
    if not path:
        return "unlinked"
    rel = triple["relation"]
    if rel == "deprecated":   # a deprecated API still exists in the release that deprecates it
        return "confirmed" if any(present(library, path, param, v) for v in kv) else "contradicted"
    if not before or not after:
        return "unverifiable"
    existed = present(library, path, param, before[-1])
    gone = not present(library, path, param, after[0])
    if rel == "removed":
        return "confirmed" if existed and gone else "contradicted"
    obj, oparam = link(library, triple["object"] or "")
    if not obj:
        return "unlinked"
    exists_after = any(present(library, obj, oparam, v) for v in after)
    return "confirmed" if existed and exists_after else "contradicted"


def removed_between(library: str) -> list[tuple[str, str, str]]:
    """Entities the KG shows disappearing: (path, last version with it, first without)."""
    from .query import load_index
    idx = load_index(library)
    kv = idx["versions"]
    out = []
    for path, e in idx["entities"].items():
        vs = set(e["versions"])
        for a, b in zip(kv, kv[1:]):
            if a in vs and b not in vs and not any(p.startswith("_") for p in path.split(".")):
                out.append((path, a, b))
    return out


# -- 5. which triples the system may use --------------------------------------------------
NEAR = re.compile(r"deprecat|remov|renam|replac|instead|expired|no longer", re.I)


def usable(c: dict) -> bool:
    """Conservative filter for using a triple in prompts and reports (not for the metrics):
    not contradicted by introspection, not a 'replacement' by the same API (behaviour changes
    the LLM wrote as replacements), and, for deprecations, the deprecated name must appear in
    the sentence close to the word that announces the change (deprecations cannot be checked
    against introspection: the API still exists)."""
    if c["status"] == "contradicted":
        return False
    obj = c.get("object") or ""
    if c["relation"] in ("replaced_by", "renamed_to") and c.get("path") and not c.get("param") and (
            c.get("object_path") == c["path"] or obj.split("(")[0] in (c["path"], c.get("subject"))):
        return False
    if c["relation"] == "deprecated":
        name = c.get("param") or (c.get("path") or c["subject"]).split("(")[0].rsplit(".", 1)[-1]
        pos = [m.start() for m in re.finditer(rf"\b{re.escape(name)}\b", c["text"])]
        kw = [m.start() for m in NEAR.finditer(c["text"])]
        return bool(pos and kw and min(abs(a - b) for a in pos for b in kw) <= 40)
    return True


# -- 6. RDF ---------------------------------------------------------------------------
def to_graph(library: str, changes: list[dict]):
    from rdflib import RDF, Graph, Literal
    from .kg import API, VAKG, entity_uri
    g = Graph()
    g.bind("vakg", VAKG)
    for i, c in enumerate(changes):
        if not c.get("path"):
            continue
        node = API[f"{library}/change/{i}"]
        subj = entity_uri(library, c["path"])
        g.add((node, RDF.type, VAKG.APIChange))
        g.add((node, VAKG.subject, subj))
        g.add((node, VAKG.changeType, Literal(c["relation"])))
        g.add((node, VAKG.inRelease, Literal(c["release"])))
        g.add((node, VAKG.verified, Literal(c["status"])))
        g.add((node, VAKG.usable, Literal(usable(c))))
        g.add((node, VAKG.sourceText, Literal(c["text"][:400])))
        if c.get("param"):
            g.add((node, VAKG.parameter, Literal(c["param"])))
        if c.get("object_path"):
            g.add((node, VAKG.replacement, entity_uri(library, c["object_path"])))
            if usable(c) and not c.get("param"):
                g.add((subj, VAKG.replacedBy, entity_uri(library, c["object_path"])))
        elif c.get("object"):
            g.add((node, VAKG.replacementName, Literal(c["object"])))
    return g
