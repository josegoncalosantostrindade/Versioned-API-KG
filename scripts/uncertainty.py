"""Calibrated uncertainty and the decision to consult the KG (objective O4).

Question: can the model's own confidence, read from the probabilities of the tokens it
generated in B0, tell when it is worth paying for a KG consultation (B3: a second
generation with the KG's report)?

1. Confidence signals for each B0 answer (only the tokens inside the code block):
     mean token probability, minimum token probability (Jain et al., 2025),
     10th percentile of the log-probabilities, share of tokens below p = 0.5, length.
2. Probability that the answer passes the tests, estimated out-of-fold (5-fold
   cross-validation, repeated 20 times, so every problem is predicted by a model that
   did not see it):
     raw-mean / raw-min   the raw probabilities, used as they come (not calibrated)
     lr-surface           logistic regression on library and kind of change
                          (the simple probabilistic baseline of the proposal)
     lr-confidence        logistic regression on the confidence signals (ours)
   Each is scored with AUROC, Brier score and ECE (10 equal-width bins).
3. Decision: consult the KG for the problems with the lowest estimated probability of
   passing. The outcome of a problem is its B3 result if consulted, its B0 result if not.
     never (B0), always (B3), B4 = raw minimum token probability below 0.5 (a fixed
     threshold, as in Jain et al.), ours = calibrated probability below 0.5, oracle.
   The curve of pass@1 against the share of consultations is drawn for every signal.

Output: results/uncertainty.json, results/figures/reliability.png, results/figures/consult_curve.png
With ``--consult RUN`` (default b3) the consulted outcome is taken from results/eval_<RUN>.json, for
example B3r; for any run other than b3 the file names get a ``_<RUN>`` suffix.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"


def code_span(tokens: list[str]) -> tuple[int, int]:
    """Indices of the tokens between the first ```python fence and the next ```."""
    text, starts = "", []
    for t in tokens:
        starts.append(len(text))
        text += t
    a = text.find("```")
    if a < 0:
        return 0, len(tokens)
    a = text.find("\n", a) + 1
    b = text.find("```", a)
    b = len(text) if b < 0 else b
    idx = [i for i, s in enumerate(starts) if a <= s < b]
    return (idx[0], idx[-1] + 1) if idx else (0, len(tokens))


def features(rec: dict) -> dict:
    i, j = code_span(rec["tokens"])
    lp = np.array(rec["logprobs"][i:j] or rec["logprobs"] or [0.0])
    return {"mean_lp": float(lp.mean()), "min_lp": float(lp.min()), "p10_lp": float(np.percentile(lp, 10)),
            "frac_low": float((lp < math.log(0.5)).mean()), "log_len": math.log(len(lp))}


def ece(p: np.ndarray, y: np.ndarray, bins: int = 10) -> float:
    """Expected calibration error: |accuracy - confidence| per bin, weighted by the bin's size."""
    edges = np.linspace(0, 1, bins + 1)
    total = 0.0
    for k in range(bins):
        m = (p >= edges[k]) & ((p < edges[k + 1]) if k < bins - 1 else (p <= edges[k + 1]))
        if m.any():
            total += m.mean() * abs(y[m].mean() - p[m].mean())
    return float(total)


def out_of_fold(make_model, X, y, repeats: int = 20) -> np.ndarray:
    pred = np.zeros(len(y))
    for seed in range(repeats):
        for tr, te in StratifiedKFold(5, shuffle=True, random_state=seed).split(X, y):
            pred[te] += make_model().fit(X[tr], y[tr]).predict_proba(X[te])[:, 1]
    return pred / repeats


def scores(p: np.ndarray, y: np.ndarray) -> dict:
    return {"auroc": round(float(roc_auc_score(y, p)), 3), "brier": round(float(brier_score_loss(y, p)), 3),
            "ece": round(ece(p, y), 3)}


def curve(p: np.ndarray, base: np.ndarray, consulted: np.ndarray) -> list[float]:
    """pass@1 when consulting the k least confident problems, k = 0..n."""
    order = np.argsort(p, kind="stable")
    out, cur = [], base.astype(float).copy()
    out.append(cur.mean())
    for i in order:
        cur[i] = consulted[i]
        out.append(cur.mean())
    return out


def policy(mask: np.ndarray, base: np.ndarray, consulted: np.ndarray) -> dict:
    res = np.where(mask, consulted, base)
    return {"consulted": round(float(mask.mean()), 3), "pass@1": round(float(res.mean()), 3)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--consult", default="b3", help="run whose results are the outcome of consulting the KG")
    run = ap.parse_args().consult
    sfx = "" if run == "b3" else f"_{run}"
    comp = {c["example_id"]: c for c in map(json.loads, open(RES / "completions_b0.jsonl"))}
    b0 = {r["example_id"]: r for r in json.load(open(RES / "eval_b0.json"))["records"]}
    b3_path = RES / f"eval_{run}.json"
    b3 = {r["example_id"]: r for r in json.load(open(b3_path))["records"]} if b3_path.exists() else None
    ids = sorted(b0, key=int)
    y = np.array([b0[i]["passed"] for i in ids], dtype=int)
    F = [features(comp[i]) for i in ids]
    names = list(F[0])
    Xc = np.array([[f[n] for n in names] for f in F])
    Xs = np.array([[b0[i]["library"], b0[i]["group"]] for i in ids])

    probs = {
        "raw-mean": np.exp(Xc[:, names.index("mean_lp")]),
        "raw-min": np.exp(Xc[:, names.index("min_lp")]),
        "lr-surface": out_of_fold(lambda: make_pipeline(OneHotEncoder(handle_unknown="ignore"),
                                                        LogisticRegression(C=1.0, max_iter=1000)), Xs, y),
        "lr-confidence": out_of_fold(lambda: make_pipeline(StandardScaler(),
                                                           LogisticRegression(C=1.0, max_iter=1000)), Xc, y),
    }
    out = {"n": len(ids), "base_rate": round(float(y.mean()), 3), "features": names,
           "calibration": {k: scores(v, y) for k, v in probs.items()}}
    print(f"B0 passes {y.sum()}/{len(y)} problems ({y.mean():.1%})\n")
    print(f"{'signal':15s} {'AUROC':>6s} {'Brier':>6s} {'ECE':>6s}")
    for k, s in out["calibration"].items():
        print(f"{k:15s} {s['auroc']:6.3f} {s['brier']:6.3f} {s['ece']:6.3f}")

    figs = RES / "figures"
    figs.mkdir(exist_ok=True)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(4.6, 4.2))
    ax.plot([0, 1], [0, 1], ls="--", c="grey", lw=0.8, label="perfect calibration")
    edges = np.linspace(0, 1, 11)
    for k in ("raw-mean", "lr-surface", "lr-confidence"):
        p = probs[k]
        xs, ys = [], []
        for a, b in zip(edges, edges[1:]):
            m = (p >= a) & (p <= b if b == 1 else p < b)
            if m.sum() >= 3:
                xs.append(p[m].mean())
                ys.append(y[m].mean())
        ax.plot(xs, ys, marker="o", label=f"{k} (ECE {out['calibration'][k]['ece']:.2f})")
    ax.set_xlabel("predicted probability of passing")
    ax.set_ylabel("observed pass rate")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(figs / "reliability.png", dpi=200)

    if b3 is None:
        print(f"\nresults/eval_{run}.json not found: run {run} first for the decision part")
        json.dump(out, open(RES / f"uncertainty{sfx}.json", "w"), indent=1)
        return

    c = np.array([b3[i]["passed"] for i in ids], dtype=int)
    n = len(ids)
    pols = {"never (B0)": np.zeros(n, bool), f"always ({run.upper()})": np.ones(n, bool),
            "B4: raw min prob < 0.5": probs["raw-min"] < 0.5,
            "ours: calibrated p < 0.5": probs["lr-confidence"] < 0.5,
            "oracle": (y == 0) & (c == 1)}
    out["policies"] = {k: policy(m, y, c) for k, m in pols.items()}
    out["consulting_helps"] = int(((y == 0) & (c == 1)).sum())
    out["consulting_hurts"] = int(((y == 1) & (c == 0)).sum())
    curves = {k: curve(probs[k], y, c) for k in probs}
    rng = np.random.default_rng(0)
    curves["random"] = list(np.mean([curve(rng.random(n), y, c) for _ in range(200)], axis=0))
    out["curves"] = {k: [round(v, 4) for v in vs] for k, vs in curves.items()}
    target = c.mean()
    out["share_to_match_always"] = {k: round(next((i / n for i, v in enumerate(vs) if v >= target - 1e-9), 1.0), 3)
                                    for k, vs in curves.items()}
    print(f"\nconsulting the KG fixes {out['consulting_helps']} problems and breaks {out['consulting_hurts']}")
    print(f"\n{'policy':28s} {'consulted':>9s} {'pass@1':>7s}")
    for k, v in out["policies"].items():
        print(f"{k:28s} {v['consulted']:9.1%} {v['pass@1']:7.1%}")
    print("\nshare of problems that must be consulted to reach the pass@1 of 'always':")
    for k, v in out["share_to_match_always"].items():
        print(f"  {k:15s} {v:.1%}")

    fig, ax = plt.subplots(figsize=(5.4, 4.0))
    xs = np.arange(n + 1) / n * 100
    for k in ("random", "raw-min", "lr-surface", "lr-confidence"):
        ax.plot(xs, np.array(curves[k]) * 100, label=k, lw=1.6 if k == "lr-confidence" else 1.0,
                ls=":" if k == "random" else "-")
    for k, mk in (("B4: raw min prob < 0.5", "s"), ("ours: calibrated p < 0.5", "o")):
        v = out["policies"][k]
        ax.scatter([v["consulted"] * 100], [v["pass@1"] * 100], marker=mk, zorder=3, label=k)
    ax.set_xlabel("problems sent to the KG (%)")
    ax.set_ylabel("pass@1 (%)")
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(figs / f"consult_curve{sfx}.png", dpi=200)
    json.dump(out, open(RES / f"uncertainty{sfx}.json", "w"), indent=1)
    print(f"\nwritten results/uncertainty{sfx}.json, results/figures/reliability.png, "
          f"results/figures/consult_curve{sfx}.png")


if __name__ == "__main__":
    main()
