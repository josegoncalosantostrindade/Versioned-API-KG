"""Live demonstration of the system, one part at a time (for the checkpoint and the presentation).

    python scripts/demo.py grafo          the KG: a SPARQL query on the Flask graph (O1)
    python scripts/demo.py changelog      relations extracted from the release notes (O2)
    python scripts/demo.py verificar      the checker and its report on a small piece of code (O3)
    python scripts/demo.py correcao [ID]  one problem before and after the KG (B0 -> B3); default 146
    python scripts/demo.py resultados     the results table and the calibration (O4)
    python scripts/demo.py tudo           everything, in this order

Only Flask is parsed live (2.5 MB, a few seconds); the other parts read files already in the repository.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

RUNS = ["b0", "b1", "b2", "b2v", "b3", "b3r"]
WHAT = {"b0": "LLM sozinho", "b1": "+ documentação (BM25)", "b2": "+ notas das release notes, antes de gerar",
        "b2v": "+ só notas verificadas", "b3": "verificação pelo grafo + 2.ª volta", "b3r": "B3 com instrução firme"}


def title(t: str) -> None:
    print(f"\n{'=' * 78}\n{t}\n{'=' * 78}")


def grafo() -> None:
    from rdflib import Graph
    from vakg.query import PREFIXES
    title("O1 · O grafo de conhecimento (RDF) e uma consulta SPARQL")
    t = time.time()
    g = Graph()
    g.parse(ROOT / "kg" / "flask.nt", format="nt")
    print(f"kg/flask.nt: {len(g):,} triplos carregados em {time.time() - t:.1f} s".replace(",", " "))
    q1 = PREFIXES + """
SELECT ?ver WHERE {
  ?f vakg:path "flask.safe_join" ; vakg:validIn ?v .
  ?v vakg:versionString ?ver .
} ORDER BY ?ver"""
    print("\nEm que versões existe flask.safe_join?" + q1)
    vers = [str(r.ver) for r in g.query(q1)]
    allv = [str(r.ver) for r in g.query(PREFIXES + "SELECT ?ver WHERE { ?v a vakg:Version ; vakg:versionString ?ver ; vakg:order ?o } ORDER BY ?o")]
    print("->", ", ".join(vers), f"(versões no grafo: {', '.join(allv)})")
    q2 = PREFIXES + """
SELECT ?param ?ver WHERE {
  ?f vakg:path "flask.send_file" ; vakg:hasParam ?p .
  ?p vakg:name ?param ; vakg:validIn ?v .
  ?v vakg:versionString ?ver .
  FILTER (?param IN ("attachment_filename", "download_name"))
}"""
    print("\nQue nome tem o parâmetro do nome do ficheiro em flask.send_file?" + q2)
    rows: dict = {}
    for r in g.query(q2):
        rows.setdefault(str(r.param), []).append(str(r.ver))
    for p, vs in sorted(rows.items()):
        print(f"-> {p}: {', '.join(sorted(vs))}")


def changelog() -> None:
    from rdflib import Graph
    from vakg.query import PREFIXES
    title("O2 · Relações extraídas das release notes pelo LLM, confirmadas pelo grafo")
    g = Graph()
    g.parse(ROOT / "kg" / "flask.nt", format="nt")            # the API (paths of the entities)
    g.parse(ROOT / "kg" / "flask.changelog.nt", format="nt")  # the changes extracted by the LLM
    q = PREFIXES + """
SELECT ?path ?type ?release ?status ?param ?rname ?text WHERE {
  ?c a vakg:APIChange ; vakg:subject ?e ; vakg:changeType ?type ;
     vakg:inRelease ?release ; vakg:verified ?status ; vakg:sourceText ?text .
  ?e vakg:path ?path .
  OPTIONAL { ?c vakg:parameter ?param }
  OPTIONAL { ?c vakg:replacementName ?rname }
  FILTER (?path IN ("flask.send_file", "flask.safe_join"))
}"""
    print(q)
    for r in g.query(q):
        what = f"{r.path}({r.param}=)" if r.param else str(r.path)
        rep = f" -> {r.rname}" if r.rname else ""
        print(f"\n- {what} · {r.type}{rep} · versão {r.release} · grafo: {r.status}")
        print(f"  frase de origem: {str(r.text)[:160]}")
    ev = json.load(open(ROOT / "results" / "changelog_eval.json"))["ALL"]
    print(f"\nEm todas as bibliotecas: {ev['triples']} relações; precisão {ev['precision_strict']:.2f}, "
          f"recall {ev['recall']:.2f}, F1 {ev['f1_strict']:.2f}")


CODE = '''import flask

app = flask.Flask(__name__)

def download(path):
    full = flask.safe_join("static", path)
    return flask.send_file(full, as_attachment=True, attachment_filename="report.txt")
'''


def verificar() -> None:
    from vakg.report import kg_report
    title("O3 · O verificador: o mesmo código em Flask 2.0.1 e em Flask 3.0.0")
    print(CODE)
    for ver in ("2.0.1", "3.0.0"):
        report, n = kg_report(CODE, "flask", ver, mark_severity=True)
        print(f"--- relatório para flask {ver}: {n} problema(s)\n{report}\n")


def correcao(pid: str = "146") -> None:
    title(f"O3 · Problema {pid}: antes (B0) e depois do grafo (B3)")
    ev = {r: {x["example_id"]: x for x in json.load(open(ROOT / "results" / f"eval_{r}.json"))["records"]} for r in ("b0", "b3")}
    prompts = {x["example_id"]: x for x in map(json.loads, open(ROOT / "data" / "prompts_b3.jsonl"))}
    b0, b3 = ev["b0"][pid], ev["b3"][pid]
    print(f"{b0['library']} {b0['version']}\n\n--- código do B0 ({'PASSA' if b0['passed'] else 'FALHA'})")
    print(b0["code"])
    print("--- relatório do grafo enviado ao modelo")
    print(prompts[pid]["report"])
    print(f"\n--- código do B3, depois da 2.ª volta ({'PASSA' if b3['passed'] else 'FALHA'})")
    print(b3["code"])
    a, b = b0["code"].splitlines(), b3["code"].splitlines()
    changed = [(x, y) for x, y in zip(a, b) if x != y]
    if changed:
        print("--- linhas que mudaram")
        for x, y in changed:
            print(f"  - {x.strip()}\n  + {y.strip()}")


def resultados() -> None:
    title("Resultados nos 141 problemas")
    ev = {r: json.load(open(ROOT / "results" / f"eval_{r}.json"))["records"] for r in RUNS}
    base = {x["example_id"]: x["passed"] for x in ev["b0"]}
    print(f"{'execução':9s} {'o que muda':42s} {'pass@1':>7s} {'ganha/perde vs B0':>18s}")
    for r in RUNS:
        recs = ev[r]
        p = sum(x["passed"] for x in recs) / len(recs)
        gain = sum(x["passed"] and not base[x["example_id"]] for x in recs)
        loss = sum(base[x["example_id"]] and not x["passed"] for x in recs)
        print(f"{r.upper():9s} {WHAT[r]:42s} {p:7.1%} {f'{gain} / {loss}':>18s}")
    u = json.load(open(ROOT / "results" / "uncertainty.json"))
    c = u["calibration"]
    title("O4 · A confiança do modelo prevê se o código vai falhar?")
    print(f"{'sinal':16s} {'AUROC':>6s} {'Brier':>6s} {'ECE':>6s}")
    for k, v in c.items():
        print(f"{k:16s} {v['auroc']:6.2f} {v['brier']:6.2f} {v['ece']:6.2f}")
    s = u["share_to_match_always"]
    print(f"\nConsultas necessárias para chegar ao resultado de consultar sempre: nossa {s['lr-confidence']:.0%}, "
          f"mínimo em bruto {s['raw-min']:.0%}, ao acaso {s['random']:.0%}")
    print("Figuras: results/figures/reliability.png e results/figures/consult_curve.png")


def main() -> None:
    args = sys.argv[1:] or ["tudo"]
    part = args[0]
    parts = {"grafo": grafo, "changelog": changelog, "verificar": verificar, "resultados": resultados}
    if part == "correcao":
        correcao(*args[1:2])
    elif part == "tudo":
        for f in (grafo, changelog, verificar, correcao, resultados):
            f()
    elif part in parts:
        parts[part]()
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
