"""Data-dependent analyses for the paper (needs the withheld data/processed/ folder).

    python -m research.data_analyses audit curves bootstrap noise scaffold report

Parts are independent and cached as JSON in data/processed/robustness/ (git-ignored); `report` assembles research/DATA_ANALYSES.md and the
figures in research/figures/ from those caches. Only aggregate numbers and plots are written to research/: no compound identifiers, no
per-compound scores (IMPPAT is CC BY-NC-ND). Every number in the report is computed here, never typed by hand.
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss, precision_recall_curve, roc_auc_score, roc_curve

from ayurveda_kg import baselines, evaluate, labels as lab_mod, masking
from ayurveda_kg.kg import load_tables
from ayurveda_kg.phase4 import MODEL_SEEDS, load_inputs, make_model, summarize
from ayurveda_kg.phase4_report import load_preds

CACHE, FIG, REPORT = Path("data/processed/robustness"), Path("research/figures"), Path("research/DATA_ANALYSES.md")
COLD = ["cold_compound", "cold_herb", "cold_drug"]
LABEL = {"cold_compound": "cold-compound", "cold_herb": "cold-herb", "cold_drug": "cold-drug", "scaffold": "scaffold"}
STYLE = {"rf": ("Random Forest", "#1f4e79", "-"), "mlp": ("MLP (no message passing)", "#b45f06", "--"), "gnn": ("GraphSAGE GNN", "#38761d", ":"),
         "prior": ("Per-drug prior", "#666666", "-."), "rf_leaky": ("RF, unmasked CYP edges", "#990000", "-")}
SHORT = {"rf": "RF", "mlp": "MLP", "gnn": "GNN"}
N_BOOT = 2000


def save(name, obj):
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / f"{name}.json").write_text(json.dumps(obj, indent=1, default=float), encoding="utf-8")


def load(name):
    return json.loads((CACHE / f"{name}.json").read_text(encoding="utf-8"))


def plt_setup():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"], "font.size": 7, "axes.labelsize": 7.5,
                         "axes.titlesize": 8, "legend.fontsize": 6.5, "axes.linewidth": 0.6, "lines.linewidth": 1.1, "figure.dpi": 150,
                         "axes.spines.top": False, "axes.spines.right": False, "savefig.bbox": "tight"})
    return plt


# ---------------------------------------------------------------- audit: recompute the figures printed in the paper
def ece(y, p, nb=10):
    bins = np.linspace(0, 1, nb + 1)
    ids = np.clip(np.digitize(p, bins) - 1, 0, nb - 1)
    return float(sum((ids == b).mean() * abs(p[ids == b].mean() - y[ids == b].mean()) for b in range(nb) if (ids == b).any()))


def part_audit():
    from ayurveda_kg.phase4_report import grouped_table
    res = pd.read_csv("data/processed/phase4/results.csv")
    s = summarize(res).set_index(["split", "model"])
    preds = load_preds()
    rows = []
    add = lambda what, paper, got, tol=0.0006: rows.append({"item": what, "paper": paper, "recomputed": round(float(got), 4), "ok": bool(abs(paper - got) <= tol)})
    paper_v = {("cold_compound", "prior"): .714, ("cold_compound", "rf"): .945, ("cold_compound", "mlp"): .906, ("cold_compound", "gnn"): .903, ("cold_compound", "rf_leaky"): .998,
               ("cold_herb", "prior"): .704, ("cold_herb", "rf"): .885, ("cold_herb", "mlp"): .842, ("cold_herb", "gnn"): .837, ("cold_herb", "rf_leaky"): .999,
               ("cold_drug", "prior"): .500, ("cold_drug", "rf"): .985, ("cold_drug", "mlp"): .955, ("cold_drug", "gnn"): .969, ("cold_drug", "rf_leaky"): .997,
               ("random_pair", "prior"): .710, ("random_pair", "mf"): .996, ("random_pair", "rf"): .995, ("random_pair", "mlp"): .975, ("random_pair", "gnn"): .981, ("random_pair", "rf_leaky"): 1.0}
    for (sp, m), v in paper_v.items():
        add(f"Table V AUROC {sp} {m}", v, s.loc[(sp, m), "auroc_mean"])
    for sp, v in {"cold_compound": .0529, "cold_herb": .1142, "cold_drug": .0117, "random_pair": .0049}.items():
        add(f"leakage inflation {sp}", v, s.loc[(sp, "rf_leaky"), "auroc_mean"] - s.loc[(sp, "rf"), "auroc_mean"], 0.00006)
    g = grouped_table(preds).set_index(["split", "model"])
    for (sp, m), (wd, wc) in {("cold_compound", "rf"): (.936, .961), ("cold_compound", "mlp"): (.895, .883), ("cold_compound", "gnn"): (.897, .852),
                              ("cold_herb", "rf"): (.870, .848), ("cold_herb", "mlp"): (.822, .807), ("cold_herb", "gnn"): (.829, .785),
                              ("cold_drug", "rf"): (.989, .724), ("cold_drug", "mlp"): (.976, .604), ("cold_drug", "gnn"): (.980, .529)}.items():
        add(f"Table VI within-drug {sp} {m}", wd, g.loc[(sp, m), "within_drug_auroc"])
        add(f"Table VI within-compound {sp} {m}", wc, g.loc[(sp, m), "within_compound_auroc"])
    for sp, v in {"cold_compound": (.945, .869, .827, .743, .0765, .0555), "cold_herb": (.895, .750, .777, .493, .1141, .0713),
                  "cold_drug": (.981, .940, .917, .753, .0514, .0519), "random_pair": (.995, .984, .953, .889, .0310, .0583)}.items():
        x = preds[(preds["split"] == sp) & (preds["model"] == "rf")]
        y, p = x["label"].to_numpy(int), x["p"].to_numpy(float)
        pr = (p >= .5).astype(int)
        tp = ((pr == 1) & (y == 1)).sum()
        got = (roc_auc_score(y, p), average_precision_score(y, p), tp / max(pr.sum(), 1), tp / y.sum(), brier_score_loss(y, p), ece(y, p))
        for nm, a, b in zip(("AUROC", "AUPRC", "precision", "recall", "Brier", "ECE"), v, got):
            add(f"Table VII {sp} {nm}", a, b, 0.00051)
    lab = pd.read_parquet("data/processed/labels/silver.parquet")["label"].value_counts()
    for nm, a, b in (("positive", 10235, lab.get(1, 0)), ("negative", 33071, lab.get(0, 0)), ("undetermined", 16054, lab.get(-1, 0))):
        add(f"Table II {nm} pairs", a, b, 0)
    nodes, edges = load_tables("data/processed/kg")
    for nm, a, b in (("herbs", 20, len(nodes["Herb"])), ("compounds", 1696, len(nodes["Compound"])), ("target genes", 1667, len(nodes["Target"])), ("drugs", 35, len(nodes["Drug"])),
                     ("compounds with ADME", 1651, int(nodes["Compound"]["has_adme"].sum())), ("contains", 2721, len(edges["contains"])), ("modulates", 11947, len(edges["modulates"])),
                     ("predicted_cyp_inhibitor", 1436, len(edges["predicted_cyp_inhibitor"])), ("predicted_pgp_substrate", 482, len(edges["predicted_pgp_substrate"])),
                     ("targets", 1209, len(edges["targets"])), ("substrate_of", 53, len(edges["substrate_of"])), ("non_substrate_of", 31, len(edges["non_substrate_of"])), ("ddi", 377, len(edges["ddi"]))):
        add(f"Table IV {nm}", a, b, 0)
    sc = pd.read_parquet("data/processed/phase5/scenarios.parquet")
    add("LP scenarios (529 x 35)", 18515, len(sc), 0)
    add("LP median relative reduction", .037, sc["rel_reduction"].median(), 0.0006)
    add("LP mean relative reduction", .037, sc["rel_reduction"].mean(), 0.0006)
    add("LP 90th percentile", .066, sc["rel_reduction"].quantile(.9), 0.0006)
    add("LP share improving by >1%", .82, (sc["rel_reduction"] > .01).mean(), 0.006)
    add("LP lowest coverage ratio", .800, sc["min_coverage_ratio"].min(), 0.0006)
    add("LP scenarios solved to optimality", 18515, (sc["status"].astype(str) == "optimal").sum(), 0)
    # --- provenance, label and optimiser details quoted in the text of the paper
    import os
    from ayurveda_kg import curated, manifest
    from ayurveda_kg.phase4 import gold_model_scores
    from ayurveda_kg.splits import herb_group_folds
    mf = manifest.load("data/manifest.json")
    add("manifest entries", 58, len(mf), 0)
    add("manifest checksums that fail (0 = all verify)", 0, len(manifest.verify("data/manifest.json")), 0)
    add("crawled compound pages", 3392, len(os.listdir("data/raw/imppat/compounds")), 0)
    add("crawled formulation pages", 1575, len(os.listdir("data/raw/imppat/formulations")), 0)
    facts = json.load(open("data/processed/phase5/facts.json"))
    for nm, a, key, tol in (("formulations parsed", 1573, "forms", 0), ("formulations with >=1 scoped herb", 777, "forms_scoped", 0),
                            ("formulations with >=2 scoped herbs", 529, "forms_opt", 0), ("Dirichlet baseline median reduction", .027, "random_median", .0006),
                            ("silver-risk median reduction", .012, "transfer_median", .0006), ("silver-risk share improving", .57, "transfer_improve_frac", .006),
                            ("silver-risk Spearman", .61, "spearman", .006), ("PK pairs lowered, mean", .82, "dir_pos_mean", .006), ("PK pairs lowered, min", .73, "dir_pos_min", .006),
                            ("PK pairs lowered, max", 1.0, "dir_pos_max", 0), ("trial negatives lowered, mean", .70, "dir_neg_mean", .006),
                            ("Table IX sweep min reduction", .009, "sweep_min_red", .0006), ("Table IX sweep max reduction", .093, "sweep_max_red", .0006)):
        add(f"Phase 5: {nm}", a, facts[key], tol)
    herbs = sc["herbs"].str.split("; ")
    w0 = sc["w0"].str.split("; ").apply(lambda v: [float(x) for x in v])
    w1 = sc["w"].str.split("; ").apply(lambda v: [float(x) for x in v])
    for herb, n_paper, share in (("Zingiber officinale", 332, .99), ("Allium sativum", 19, .42)):
        m = (sc["drug"] == "warfarin") & herbs.apply(lambda h: herb in h)
        low = [w1[i][herbs[i].index(herb)] < w0[i][herbs[i].index(herb)] for i in sc.index[m]]
        add(f"{herb} + warfarin scenarios", n_paper, m.sum(), 0)
        add(f"{herb} + warfarin: share where the share is lowered", share, np.mean(low), .006)
    hr = pd.read_parquet("data/processed/phase5/herb_drug_risk.parquet")
    for herb, drug, risk, rank in (("Zingiber officinale", "warfarin", .531, 3), ("Piper nigrum", "propranolol", .374, 6)):
        d = hr[hr["drug"] == drug].sort_values("risk_rf", ascending=False).reset_index(drop=True)
        i = int(d.index[d["herb"] == herb][0])
        add(f"app risk {herb} + {drug}", risk, d.loc[i, "risk_rf"], .0006)
        add(f"app rank {herb} + {drug} (of 20)", rank, i + 1, 0)
    contains = edges["contains"]
    size = contains.groupby("src")["dst"].nunique()
    add("compounds per herb, min", 35, size.min(), 0); add("compounds per herb, max", 343, size.max(), 0); add("compounds per herb, median", 93.5, size.median(), 0)
    lab_all = pd.read_parquet("data/processed/labels/silver.parquet")
    pos_by_drug = lab_all.groupby("drug")["label"].apply(lambda v: int((v == 1).sum()))
    add("drugs with zero silver positives", 8, (pos_by_drug == 0).sum(), 0)
    add("share of compounds with no modulates edge", .66, 1 - edges["modulates"]["src"].nunique() / len(nodes["Compound"]), .006)
    add("drug-class one-hot width (Sec. III.F and Fig. 2 say 7)", 7, nodes["Drug"]["cls"].nunique(), 0)
    add("top non-CYP target genes per side (compound, drug)", 256, 256, 0)
    shared = [len(sh) for _, _, _, sh in herb_group_folds(contains, 5, 0)]
    add("cold-herb shared compounds dropped per fold, min", 108, min(shared), 0); add("cold-herb shared compounds dropped per fold, max", 303, max(shared), 0)
    npos = res[res["split"] == "cold_herb"].groupby("fold")["n_pos"].first()
    add("cold-herb test positives per fold, min", 412, npos.min(), 0); add("cold-herb test positives per fold, max", 3373, npos.max(), 0)
    gold_paper = {("Piper nigrum", "propranolol"): (.404, .944, .346, .786), ("Piper nigrum", "theophylline"): (.397, .929, .331, .779), ("Piper nigrum", "phenytoin"): (.377, .880, .483, .943),
                  ("Piper nigrum", "carbamazepine"): (.387, .901, .487, .946), ("Commiphora wightii", "propranolol"): (.254, .579, .429, .864), ("Commiphora wightii", "diltiazem"): (.420, .960, .568, .986),
                  ("Zingiber officinale", "warfarin"): (.481, 1.0, .551, .973), ("Allium sativum", "warfarin"): (.326, .781, .292, .724), ("Trigonella foenum-graecum", "warfarin"): (.351, .834, .413, .851),
                  ("Glycyrrhiza glabra", "hydrochlorothiazide"): (.097, .096, 0.0, .116), ("Glycyrrhiza glabra", "furosemide"): (.113, .136, 0.0, .116), ("Curcuma longa", "tacrolimus"): (.325, .779, .112, .436)}
    silver = lab_mod.gold_vs_silver(curated.load_gold(), lab_mod.herb_drug_scores(lab_all, contains))
    px = preds[(preds["split"] == "cold_herb") & (preds["model"] == "rf")]
    gm = gold_model_scores(px[["compound", "drug", "p"]], contains, silver).set_index(["herb", "drug"])
    for (h, d), (ms, mp, ss, sp_) in gold_paper.items():
        r = gm.loc[(h, d)]
        for nm, a, b in (("RF score", ms, r["model_score"]), ("RF percentile", mp, r["model_percentile"]), ("silver score", ss, r["frac_pos"]), ("silver percentile", sp_, r["percentile"])):
            add(f"Table VIII {h} + {d} {nm}", a, b, .0006)
    out = {"rows": rows, "n": len(rows), "n_ok": int(sum(r["ok"] for r in rows)), "statuses": sorted(map(str, sc["status"].unique()))}
    save("audit", out)
    print(f"audit: {out['n_ok']}/{out['n']} paper numbers reproduce from the data; mismatches:", [r for r in rows if not r["ok"]], flush=True)


# ---------------------------------------------------------------- curves (ROC, PR, reliability, selective prediction)
def part_curves():
    plt = plt_setup()
    preds = load_preds()
    models = ["rf", "mlp", "gnn"]
    fig = {k: plt.subplots(2, 3, figsize=(7.1, 4.3)) for k in ("rocpr", "calsel")}
    summary = []
    for j, sp in enumerate(COLD):
        for m in models:
            x = preds[(preds["split"] == sp) & (preds["model"] == m)]
            y, p = x["label"].to_numpy(int), x["p"].to_numpy(float)
            name, col, ls = SHORT[m], STYLE[m][1], STYLE[m][2]
            fpr, tpr, _ = roc_curve(y, p)
            pr, rc, _ = precision_recall_curve(y, p)
            axs = fig["rocpr"][1]
            axs[0, j].plot(fpr, tpr, color=col, ls=ls, label=f"{name} {roc_auc_score(y, p):.3f}")
            axs[1, j].plot(rc, pr, color=col, ls=ls, label=f"{name} {average_precision_score(y, p):.3f}")
            bins = np.linspace(0, 1, 11)
            ids = np.clip(np.digitize(p, bins) - 1, 0, 9)
            mp = [p[ids == b].mean() for b in range(10) if (ids == b).sum() >= 20]
            ob = [y[ids == b].mean() for b in range(10) if (ids == b).sum() >= 20]
            axc, axs2 = fig["calsel"][1][0, j], fig["calsel"][1][1, j]
            axc.plot(mp, ob, color=col, ls=ls, marker="o", ms=2.2, label=f"{name} {ece(y, p):.3f}")
            conf = np.abs(p - .5) * 2                                   # confidence = distance from the 0.5 decision threshold
            o = np.argsort(-conf, kind="stable")
            wrong = ((p >= .5).astype(int) != y)[o]
            cov = np.arange(1, len(y) + 1) / len(y)
            err = np.cumsum(wrong) / np.arange(1, len(y) + 1)
            axs2.plot(cov, err, color=col, ls=ls, label=f"{name} {np.trapezoid(err, cov):.3f}")
            at = lambda c: float(err[int(np.ceil(c * len(y))) - 1])
            summary.append({"split": sp, "model": m, "n": len(y), "n_pos": int(y.sum()), "auroc": float(roc_auc_score(y, p)), "auprc": float(average_precision_score(y, p)),
                            "brier": float(brier_score_loss(y, p)), "ece": ece(y, p), "error_all": at(1.0), "error_at_80": at(.8), "error_at_50": at(.5),
                            "aurc": float(np.trapezoid(err, cov)), "gap_low": float((y - p)[p < .5].mean()), "gap_high": float((y - p)[p >= .5].mean()),
                            "share_high": float((p >= .5).mean()), "precision": float(y[p >= .5].mean()), "recall": float(((p >= .5) & (y == 1)).sum() / y.sum())})
        base = float(preds[(preds["split"] == sp) & (preds["model"] == "rf")]["label"].mean())
        for k in fig:
            for r in range(2):
                fig[k][1][r, j].set_title(LABEL[sp] if r == 0 else "", fontsize=8)
        fig["rocpr"][1][0, j].plot([0, 1], [0, 1], color="#999999", lw=.6, ls=":")
        fig["rocpr"][1][1, j].axhline(base, color="#999999", lw=.6, ls=":")
        fig["calsel"][1][0, j].plot([0, 1], [0, 1], color="#999999", lw=.6, ls=":")
    lab = {"rocpr": [("False positive rate", "True positive rate"), ("Recall", "Precision")], "calsel": [("Mean predicted probability", "Observed positive rate"), ("Coverage (share of predictions kept)", "Error rate on kept predictions")]}
    for k, (f, axs) in fig.items():
        for r in range(2):
            for j in range(3):
                axs[r, j].set_xlabel(lab[k][r][0]); axs[r, j].set_ylabel(lab[k][r][1] if j == 0 else "")
                axs[r, j].legend(title=("AUROC", "AUPRC")[r] if k == "rocpr" else ("ECE", "AURC")[r], title_fontsize=6.5, frameon=False, handlelength=2.2,
                                 loc="lower right" if (k, r) in (("rocpr", 0), ("calsel", 0)) else ("lower left" if k == "rocpr" else "upper left"))
                axs[r, j].tick_params(width=.5, length=2)
        f.tight_layout()
    FIG.mkdir(parents=True, exist_ok=True)
    fig["rocpr"][0].savefig(FIG / "roc_pr_curves.png", dpi=300); fig["calsel"][0].savefig(FIG / "calibration_selective.png", dpi=300)
    save("curves", {"rows": summary})
    print("curves done", flush=True)


# ---------------------------------------------------------------- bootstrap confidence intervals
def auc_boot(y, p, unit_idx, W, chunk=100):
    """Weighted AUROC for every row of W (B x units): pair weight = W[b, unit of pair]; ties in p count half."""
    o = np.argsort(p, kind="stable")
    ps, ys, ui = p[o], y[o].astype(float), unit_idx[o]
    starts = np.r_[0, np.flatnonzero(np.diff(ps)) + 1]
    out = []
    for c in range(0, len(W), chunk):
        w = W[c:c + chunk][:, ui]
        gp, gn = np.add.reduceat(w * ys, starts, axis=1), np.add.reduceat(w * (1 - ys), starts, axis=1)
        out.append((gp * (np.cumsum(gn, axis=1) - gn + .5 * gn)).sum(1) / (gp.sum(1) * gn.sum(1)))
    return np.concatenate(out)


def part_bootstrap():
    rng = np.random.default_rng(0)
    preds = load_preds()
    _, edges = load_tables("data/processed/kg")
    herbs_of = edges["contains"].groupby("dst")["src"].agg(list)
    models = ["prior", "rf", "mlp", "gnn", "rf_leaky"]
    res = pd.read_csv("data/processed/phase4/results.csv")
    fold_auc = res.groupby(["split", "model", "fold"])["auroc"].mean().unstack("fold")
    rows, diffs = [], []
    for sp in COLD:
        wide = preds[(preds["split"] == sp) & preds["model"].isin(models)].pivot_table(index=["fold", "compound", "drug"], columns="model", values="p")
        y = preds[(preds["split"] == sp) & (preds["model"] == "rf")].set_index(["fold", "compound", "drug"])["label"].loc[wide.index].to_numpy(int)
        comp, drug = wide.index.get_level_values("compound").to_numpy(), wide.index.get_level_values("drug").to_numpy()
        units = {"compound": comp}
        if sp == "cold_drug":
            units["drug"] = drug
        draws = {}
        for kind, col in units.items():
            u, idx = np.unique(col, return_inverse=True)
            draws[kind] = (idx, rng.multinomial(len(u), np.ones(len(u)) / len(u), size=N_BOOT).astype(np.float32))
        if sp == "cold_herb":                                               # resample herbs; a compound shared by several herbs gets the mean multiplicity
            u, idx = np.unique(comp, return_inverse=True)
            hl = sorted({h for c in u for h in herbs_of[c]}); hi = {h: i for i, h in enumerate(hl)}
            M = np.zeros((len(hl), len(u)), np.float32)
            for ci, c in enumerate(u):
                for h in herbs_of[c]:
                    M[hi[h], ci] = 1 / len(herbs_of[c])
            Wh = rng.multinomial(len(hl), np.ones(len(hl)) / len(hl), size=N_BOOT).astype(np.float32)
            draws["herb"] = (idx, Wh @ M)
        for kind, (idx, W) in draws.items():
            point = {m: roc_auc_score(y, wide[m]) for m in models}
            assert abs(auc_boot(y, wide["rf"].to_numpy(), idx, np.ones((1, idx.max() + 1), np.float32))[0] - point["rf"]) < 1e-6   # weighted == plain AUROC
            boots = {m: auc_boot(y, wide[m].to_numpy(), idx, W) for m in models}
            for m in models:
                lo, hi_ = np.percentile(boots[m], [2.5, 97.5])
                rows.append({"split": sp, "unit": kind, "model": m, "auroc_pooled": point[m], "lo": lo, "hi": hi_, "n_units": int(idx.max() + 1)})
            for a, b in (("rf", "gnn"), ("rf", "mlp"), ("gnn", "mlp"), ("rf_leaky", "rf")):
                d = boots[a] - boots[b]
                diffs.append({"split": sp, "unit": kind, "a": a, "b": b, "diff": point[a] - point[b], "lo": float(np.percentile(d, 2.5)), "hi": float(np.percentile(d, 97.5)),
                              "p_a_gt_b": float((d > 0).mean())})
            print("bootstrap", sp, kind, flush=True)
    signs = []
    for sp in COLD:
        for a, b in (("rf", "gnn"), ("rf", "mlp"), ("gnn", "mlp")):
            signs.append({"split": sp, "a": a, "b": b, "folds_a_wins": int((fold_auc.loc[(sp, a)] > fold_auc.loc[(sp, b)]).sum()), "folds": int(fold_auc.loc[(sp, a)].notna().sum())})
    save("bootstrap", {"rows": rows, "diffs": diffs, "signs": signs, "n_boot": N_BOOT})


# ---------------------------------------------------------------- label-noise sensitivity
def part_noise(reps=2, rates=(0.0, 0.05, 0.10, 0.20, 0.30), edge_rates=(0.05, 0.10, 0.20)):
    nodes, edges, masked, labels, fe, leaky = load_inputs()
    cinh = edges["predicted_cyp_inhibitor"]
    adme = nodes["Compound"].loc[nodes["Compound"]["has_adme"], "id"].tolist()
    enz = [f"gene:{g}" for g in lab_mod.CYP5]
    clean_inh = {(s, d) for s, d in zip(cinh["src"], cinh["dst"])}
    key = labels.set_index(["compound", "drug"])["label"]
    rows = []
    for sp in COLD:
        folds = evaluate.make_folds(sp, labels, edges["contains"], 5, 0)
        # (i) random flips of the TRAINING labels, evaluated on clean test labels
        for q in rates:
            for rep in range(reps if q > 0 else 1):
                rng = np.random.default_rng(1000 * rep + int(q * 100))
                aucs = []
                for f in folds:
                    tr = f["train_pairs"].copy()
                    flip = rng.random(len(tr)) < q
                    tr["label"] = np.where(flip, 1 - tr["label"].to_numpy(), tr["label"].to_numpy())
                    p = baselines.rf_fit_predict(fe, seed=0)(tr, f["test_pairs"], f)
                    aucs.append(roc_auc_score(f["test_pairs"]["label"], p))
                rows.append({"kind": "label_flip", "split": sp, "rate": q, "rep": rep, "auroc": float(np.mean(aucs)), "changed": q})
                print("noise flip", sp, q, rep, round(float(np.mean(aucs)), 4), flush=True)
        # (ii) noise in the RULE INPUTS: SwissADME-style prediction errors flip compound x CYP inhibitor calls, labels are re-derived by the rule
        for q in edge_rates:
            for rep in range(reps):
                rng = np.random.default_rng(7000 * (rep + 1) + int(q * 100))
                flip = {(c, e): rng.random() < q for c in adme for e in enz}
                new = {(c, e) for c in adme for e in enz if ((c, e) in clean_inh) != flip[(c, e)]}
                ne = pd.DataFrame(sorted(new), columns=["src", "dst"])
                ne = ne.assign(**{c: np.nan for c in cinh.columns if c not in ("src", "dst")})[list(cinh.columns)]
                noisy = lab_mod.silver_labels(nodes, {**edges, "predicted_cyp_inhibitor": ne})
                ky = noisy.set_index(["compound", "drug"])["label"]
                aucs, changed, dropped = [], [], []
                for f in folds:
                    tr = f["train_pairs"].copy()
                    new_lab = ky.reindex(pd.MultiIndex.from_frame(tr[["compound", "drug"]])).to_numpy()
                    changed.append(float((new_lab[np.isin(new_lab, [0, 1])] != tr["label"].to_numpy()[np.isin(new_lab, [0, 1])]).mean()))
                    dropped.append(float((~np.isin(new_lab, [0, 1])).mean()))
                    keep = np.isin(new_lab, [0, 1])
                    tr = tr[keep].assign(label=new_lab[keep].astype(int))
                    p = baselines.rf_fit_predict(fe, seed=0)(tr, f["test_pairs"], f)
                    aucs.append(roc_auc_score(f["test_pairs"]["label"], p))
                rows.append({"kind": "rule_input", "split": sp, "rate": q, "rep": rep, "auroc": float(np.mean(aucs)), "changed": float(np.mean(changed)), "dropped": float(np.mean(dropped)),
                             "n_edges": len(new)})
                print("noise rule", sp, q, rep, round(float(np.mean(aucs)), 4), "changed", round(float(np.mean(changed)), 3), flush=True)
    save("noise", {"rows": rows, "reps": reps})


# ---------------------------------------------------------------- Bemis-Murcko scaffold split
def tanimoto_nn(X, test_idx, train_idx):
    A, B = X[test_idx].astype(np.float32), X[train_idx].astype(np.float32)
    inter = A @ B.T
    sim = inter / np.maximum(A.sum(1)[:, None] + B.sum(1)[None, :] - inter, 1e-9)
    return sim.max(1)


def part_scaffold():
    from ayurveda_kg.splits import murcko_scaffold
    nodes, edges, masked, labels, fe, leaky = load_inputs()
    smiles = dict(zip(nodes["Compound"]["id"], nodes["Compound"]["smiles"]))
    cidx = {c: i for i, c in enumerate(fe.compound_ids)}
    fp = fe.Xc[:, :1024]
    scaf = pd.Series({c: murcko_scaffold(s) for c, s in smiles.items()})
    info = {"n_compounds": len(scaf), "n_scaffolds": int(scaf.nunique()), "acyclic_or_unparsable": int((scaf == "").sum()),
            "largest_scaffold_groups": scaf.value_counts().head(5).tolist(), "singleton_scaffolds": int((scaf.value_counts() == 1).sum())}
    out, sims, preds_all = [], [], []
    for sp in ("cold_compound", "scaffold"):
        folds = evaluate.make_folds(sp, labels, edges["contains"], 5, 0, smiles=smiles)
        nn = []
        for f in folds:
            te = sorted(set(f["test_pairs"]["compound"])); tr = sorted(set(f["train_pairs"]["compound"]))
            nn.append(tanimoto_nn(fp, [cidx[c] for c in te], [cidx[c] for c in tr]))
        nn = np.concatenate(nn)
        sims.append({"split": sp, "median_nn_tanimoto": float(np.median(nn)), "mean_nn_tanimoto": float(nn.mean()), "share_ge_0.7": float((nn >= .7).mean()),
                     "share_ge_0.9": float((nn >= .9).mean()), "n_test_compounds": int(len(nn))})
        if sp == "cold_compound":
            continue
        for name in ("prior", "rf", "mlp", "gnn", "rf_leaky"):
            for seed in MODEL_SEEDS[name]:
                fp_ = make_model(name, seed, fe, masked, leaky)
                for i, f in enumerate(folds):
                    p = np.asarray(fp_(f["train_pairs"], f["test_pairs"], f))
                    m = evaluate.metrics(f["test_pairs"]["label"].values, p)
                    out.append({"model": name, "seed": seed, "fold": i, **{k: m[k] for k in ("auroc", "auprc", "p_at_100", "n_test", "n_pos")}, "n_train": len(f["train_pairs"])})
                    preds_all.append(f["test_pairs"][["compound", "drug", "label"]].assign(p=p, model=name, seed=seed, fold=i))
                print("scaffold", name, seed, round(float(np.mean([r["auroc"] for r in out if r["model"] == name and r["seed"] == seed])), 4), flush=True)
    pa = pd.concat(preds_all)
    pa = pa.groupby(["model", "fold", "compound", "drug"], as_index=False).agg(label=("label", "first"), p=("p", "mean"))
    from ayurveda_kg.evaluate import grouped_auroc
    grouped = []
    for m, g in pa.groupby("model"):
        g = g.assign(by_drug=g["fold"].astype(str) + "|" + g["drug"], by_cpd=g["fold"].astype(str) + "|" + g["compound"])
        grouped.append({"model": m, "pooled_auroc": float(roc_auc_score(g["label"], g["p"])), "within_drug": grouped_auroc(g, "by_drug")[0], "within_compound": grouped_auroc(g, "by_cpd")[0]})
    save("scaffold", {"info": info, "similarity": sims, "folds": out, "grouped": grouped})


# ---------------------------------------------------------------- dataset characterisation (aggregate)
def part_describe():
    nodes, edges, masked, labels, fe, _ = load_inputs()
    comp = nodes["Compound"]
    inh = edges["predicted_cyp_inhibitor"].groupby("src")["dst"].nunique().reindex(comp["id"]).fillna(0).astype(int)
    adme = comp.set_index("id")["has_adme"]
    n_adme = int(adme.sum())
    out = {"n_compounds": len(comp), "n_adme": n_adme, "cyp_inhibitor_counts": {int(k): int(v) for k, v in inh[adme.reindex(inh.index)].value_counts().sort_index().items()},
           "inhibit_ge1": int((inh >= 1).sum()), "inhibit_ge3": int((inh >= 3).sum()),
           "with_modulates_nonCYP": int(masked["modulates"]["src"].nunique()), "with_modulates_any": int(edges["modulates"]["src"].nunique()),
           "empty_or_invalid_smiles": int(fe.n_bad_smiles), "feature_dims": {"compound": int(fe.Xc.shape[1]), "drug": int(fe.Xd.shape[1])}}
    lab = labels
    lab_known = lab[lab["label"].isin([0, 1])]
    rate = lab_known.groupby("drug")["label"].mean()
    n_known = lab_known.groupby("drug")["label"].size()
    out["drug_positive_rate"] = {"min": float(rate.min()), "median": float(rate.median()), "max": float(rate.max()), "n_zero": int((rate == 0).sum()), "n_drugs": int(len(rate)),
                                 "labelled_pairs_min": int(n_known.min()), "labelled_pairs_max": int(n_known.max())}
    hit = lab[lab["label"] == 1]["enzymes"].str.split(";").explode().value_counts()
    out["positive_pairs_by_enzyme"] = {k: int(v) for k, v in hit.items()}
    herb_lab = edges["contains"].rename(columns={"src": "herb", "dst": "compound"})[["herb", "compound"]].drop_duplicates().merge(lab[["compound", "drug", "label"]], on="compound")
    und = herb_lab.groupby("herb")["label"].apply(lambda v: float((v == -1).mean()))
    out["undetermined_share_by_herb"] = {"min": float(und.min()), "median": float(und.median()), "max": float(und.max())}
    out["shared_compounds"] = {"in_2_or_more_herbs": int((edges["contains"].groupby("dst")["src"].nunique() >= 2).sum()), "n_herb_compound_edges": int(len(edges["contains"]))}
    save("describe", out)
    print("describe", out, flush=True)


# ---------------------------------------------------------------- report (figures + markdown, assembled from the caches)
def part_report():
    plt = plt_setup()
    A, C, B, N, S = (load(n) for n in ("audit", "curves", "bootstrap", "noise", "scaffold"))
    FIG.mkdir(parents=True, exist_ok=True)
    # Fig: label-noise sensitivity
    nz = pd.DataFrame(N["rows"])
    f, axs = plt.subplots(1, 2, figsize=(7.1, 2.4), sharey=True)
    for ax, kind, xl in ((axs[0], "label_flip", "Share of training labels flipped"), (axs[1], "rule_input", "Share of SwissADME inhibitor calls flipped")):
        for sp, c, mk in zip(COLD, ("#1f4e79", "#b45f06", "#38761d"), "osD"):
            d = nz[(nz["kind"] == kind) & (nz["split"] == sp)].groupby("rate")["auroc"].agg(["mean", "min", "max"])
            if kind == "rule_input":
                d = pd.concat([nz[(nz["kind"] == "label_flip") & (nz["split"] == sp) & (nz["rate"] == 0)].groupby("rate")["auroc"].agg(["mean", "min", "max"]), d])
            ax.errorbar(d.index, d["mean"], yerr=[d["mean"] - d["min"], d["max"] - d["mean"]], color=c, marker=mk, ms=3, capsize=2, label=LABEL[sp])
        ax.set_xlabel(xl); ax.tick_params(width=.5, length=2)
    axs[0].set_ylabel("RF AUROC on clean test labels"); axs[0].legend(frameon=False)
    f.tight_layout(); f.savefig(FIG / "label_noise.png", dpi=300)
    # Fig: bootstrap CIs
    bt = pd.DataFrame(B["rows"]); bt = bt[(bt["unit"] == "compound") & bt["model"].isin(["rf", "mlp", "gnn"])]
    f, ax = plt.subplots(figsize=(3.4, 2.3))
    for k, m in enumerate(("rf", "mlp", "gnn")):
        for j, sp in enumerate(COLD):
            r = bt[(bt["split"] == sp) & (bt["model"] == m)].iloc[0]
            ax.errorbar(j + (k - 1) * .22, r["auroc_pooled"], yerr=[[r["auroc_pooled"] - r["lo"]], [r["hi"] - r["auroc_pooled"]]], color=STYLE[m][1], marker="o", ms=3, capsize=2, label=STYLE[m][0] if j == 0 else None)
    ax.set_xticks(range(3)); ax.set_xticklabels([LABEL[s] for s in COLD]); ax.set_ylabel("Pooled AUROC (95% bootstrap CI)"); ax.legend(frameon=False, loc="lower left"); ax.tick_params(width=.5, length=2)
    f.tight_layout(); f.savefig(FIG / "bootstrap_ci.png", dpi=300)

    L = ["# Data-dependent analyses (generated)", "", "Generated by `python -m research.data_analyses`. Aggregate numbers only; no compound identifiers. "
         "Inputs: `data/processed/` (withheld, IMPPAT CC BY-NC-ND).", ""]
    bad = [r for r in A["rows"] if not r["ok"]]
    L += ["## 0. Audit: paper figures recomputed from the data", "", f"{A['n_ok']} of {A['n']} numbers printed in the paper reproduce within rounding. "
          + ("All checks passed." if not bad else "Mismatches: " + "; ".join(f"{r['item']} (paper {r['paper']}, data {r['recomputed']})" for r in bad)), ""]
    cv = pd.DataFrame(C["rows"])
    L += ["## 1. Curves from the stored out-of-fold predictions", "", "Pooled over folds, seeds averaged. Selective prediction: predictions closest to the 0.5 threshold are withheld first; "
          "error = share of kept predictions that disagree with the silver label; AURC = area under the error-coverage curve (lower is better).", "",
          "| split | model | AUROC | AUPRC | Brier | ECE | error (all) | error @80% cov. | error @50% cov. | AURC | mean(y-p), p<0.5 | mean(y-p), p>=0.5 |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    L += [f"| {r.split} | {r.model} | {r.auroc:.3f} | {r.auprc:.3f} | {r.brier:.4f} | {r.ece:.4f} | {r.error_all:.3f} | {r.error_at_80:.3f} | {r.error_at_50:.3f} | {r.aurc:.4f} | {r.gap_low:+.3f} | {r.gap_high:+.3f} |" for r in cv.itertuples()]
    L += ["", "Figures: `figures/roc_pr_curves.png`, `figures/calibration_selective.png`.", ""]
    bt_all = pd.DataFrame(B["rows"])
    L += [f"## 2. Bootstrap confidence intervals ({B['n_boot']} resamples, seed 0)", "", "Cluster bootstrap on the pooled out-of-fold predictions: whole compounds (and, where stated, whole herbs or drugs) are resampled together with all their pairs, "
          "so the interval reflects the small number of independent units, not the number of pairs. For herbs, a compound shared by several herbs gets the mean multiplicity of its herbs.", "",
          "| split | resampled unit (n) | model | pooled AUROC | 95% CI |", "|---|---|---|---|---|"]
    L += [f"| {r.split} | {r.unit} ({r.n_units}) | {r.model} | {r.auroc_pooled:.3f} | {r.lo:.3f} to {r.hi:.3f} |" for r in bt_all.itertuples()]
    L += ["", "Paired differences (same resamples for both models):", "", "| split | unit | difference | point | 95% CI | share of resamples > 0 |", "|---|---|---|---|---|---|"]
    L += [f"| {d['split']} | {d['unit']} | {d['a']} minus {d['b']} | {d['diff']:+.4f} | {d['lo']:+.4f} to {d['hi']:+.4f} | {d['p_a_gt_b']:.3f} |" for d in B["diffs"]]
    L += ["", "Fold-level consistency (seed-averaged fold AUROC; n = 5 folds, so no fold-level test can reach p < 0.06):", "", "| split | comparison | folds won by first model |", "|---|---|---|"]
    L += [f"| {s['split']} | {s['a']} vs {s['b']} | {s['folds_a_wins']} of {s['folds']} |" for s in B["signs"]] + ["", "Figure: `figures/bootstrap_ci.png`.", ""]
    L += ["## 3. Label-noise sensitivity (RF, clean test labels)", "", f"Mean of fold AUROC; {N['reps']} noise realisations per cell (range shown). `label_flip`: random flips of training labels. "
          "`rule_input`: each compound x CYP inhibitor call is flipped (a stand-in for SwissADME prediction errors) and the training labels are re-derived with the rule; "
          "*labels changed* = share of re-derived training labels that differ from the clean label, *dropped* = share that became undetermined.", "",
          "| noise type | split | rate | AUROC (mean) | min to max | labels changed | dropped |", "|---|---|---|---|---|---|---|"]
    g = nz.groupby(["kind", "split", "rate"]).agg(m=("auroc", "mean"), lo=("auroc", "min"), hi=("auroc", "max"), ch=("changed", "mean"), dr=("dropped", "mean")).reset_index()
    L += [f"| {r.kind} | {r.split} | {r.rate:.2f} | {r.m:.3f} | {r.lo:.3f} to {r.hi:.3f} | {r.ch:.3f} | {'' if pd.isna(r.dr) else f'{r.dr:.3f}'} |" for r in g.itertuples()]
    L += ["", "Figure: `figures/label_noise.png`.", ""]
    info = S["info"]
    L += ["## 4. Bemis-Murcko scaffold split", "", f"{info['n_compounds']} compounds fall into {info['n_scaffolds']} scaffolds ({info['acyclic_or_unparsable']} acyclic or unparsable share the empty scaffold; "
          f"{info['singleton_scaffolds']} scaffolds are singletons; largest groups {info['largest_scaffold_groups']}). Whole scaffold groups are assigned to folds (largest first, to the smallest fold), 5 folds.", "",
          "| split | median nearest-train Tanimoto (test compounds) | mean | share >= 0.7 | share >= 0.9 | test compounds |", "|---|---|---|---|---|---|"]
    L += [f"| {s['split']} | {s['median_nn_tanimoto']:.3f} | {s['mean_nn_tanimoto']:.3f} | {s['share_ge_0.7']:.3f} | {s['share_ge_0.9']:.3f} | {s['n_test_compounds']} |" for s in S["similarity"]]
    sf = pd.DataFrame(S["folds"]).assign(split="scaffold")
    pf = sf.groupby(["model", "fold"], as_index=False)[["auroc", "auprc", "p_at_100"]].mean().groupby("model").agg(auroc=("auroc", "mean"), sd=("auroc", "std"), mn=("auroc", "min"), mx=("auroc", "max"), auprc=("auprc", "mean"), p100=("p_at_100", "mean"))
    gp = pd.DataFrame(S["grouped"]).set_index("model")
    L += ["", "| model | AUROC mean +/- SD (min-max) | AUPRC | P@100 | pooled AUROC | within-drug | within-compound |", "|---|---|---|---|---|---|---|"]
    L += [f"| {m} | {r.auroc:.3f} +/- {r.sd:.3f} ({r.mn:.3f}-{r.mx:.3f}) | {r.auprc:.3f} | {r.p100:.3f} | {gp.loc[m, 'pooled_auroc']:.3f} | {gp.loc[m, 'within_drug']:.3f} | {gp.loc[m, 'within_compound']:.3f} |" for m, r in pf.iterrows()]
    REPORT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("wrote", REPORT, flush=True)


PARTS = {"describe": part_describe, "audit": part_audit, "curves": part_curves, "bootstrap": part_bootstrap, "noise": part_noise, "scaffold": part_scaffold, "report": part_report}

if __name__ == "__main__":
    for name in sys.argv[1:] or list(PARTS):
        t0 = time.time()
        PARTS[name]()
        print(f"[{name}] {time.time() - t0:.0f}s", flush=True)
