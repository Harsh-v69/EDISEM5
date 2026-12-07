"""CSV and PDF exports of RESULTS (scores, metrics, evidence). The restricted source tables (compound lists with identifiers/structures,
target edges, raw pages) are never exported; a pair report lists only that pair's compounds with their scores, as the explanation of the result."""
from __future__ import annotations

import csv
import io
import json
from datetime import datetime, timezone

from app import config
from app.services import interaction as svc
from app.services.store import DataStore

LICENCE_NOTE = ("Derived results only. Source data may be IMPPAT-derived (CC BY-NC-ND 4.0): for local research use, do not redistribute.")


def _csv(rows: list[dict], header_comments: list[str]) -> str:
    buf = io.StringIO()
    for c in header_comments:
        buf.write(f"# {c}\n")
    if rows:
        w = csv.DictWriter(buf, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return buf.getvalue()


def _head(kind: str, store: DataStore) -> list[str]:
    from app.services.provenance import provenance
    return [f"{config.APP_NAME} export: {kind}", f"generated {datetime.now(timezone.utc).isoformat(timespec='seconds')}",
            f"data source: {provenance()['source']}", config.NOTICE, LICENCE_NOTE]


def matrix_csv(store: DataStore) -> str:
    svc.require_core(store)
    m = store.mech.set_index(["herb", "drug"])
    rows = []
    for r in store.hd_risk.sort_values(["herb", "drug"]).itertuples():
        key = (r.herb, r.drug)
        mech = m.loc[key] if key in m.index else None
        n_lab = int(mech["n_labelled"]) if mech is not None else 0
        rows.append({"herb": r.herb, "drug": r.drug, "mechanistic_score": (round(float(mech["frac_pos"]), 4) if n_lab > 0 else ""),
                     "n_labelled_compounds": n_lab, "research_risk": round(float(r.risk_rf), 4), "n_compounds": int(r.n_compounds)})
    return _csv(rows, _head("herb-drug score matrix (research scores, not interaction probabilities)", store))


def pair_csv(store: DataStore, herb_id: str, drug_id: str) -> str:
    a = svc.analyze(store, herb_id, drug_id)
    rows = [{"compound": c["name"], "label": c["label_name"], "shared_enzymes": ";".join(c["shared_enzymes"]),
             "p_research": "" if c["p"] is None else round(c["p"], 4), "contribution_to_herb_risk": "" if c["contribution"] is None else round(c["contribution"], 6)}
            for c in a["compounds"]]
    return _csv(rows, _head(f"{a['herb']['name']} + {a['drug']['name']}", store) +
                [f"mechanistic: {a['math']['mechanistic']}", f"research_risk: {a['math']['research_risk']}", f"percentile: {a['math']['percentile']}"])


def metrics_csv(store: DataStore) -> str:
    from app.services import models
    return _csv(models.summary()["rows"], _head("model evaluation summary (agreement with rule-made silver labels)", store))


def evidence_csv(store: DataStore) -> str:
    rows = [] if store.gold is None else store.gold.to_dict("records")
    return _csv(rows, _head("curated literature gold set (preliminary, pending expert review)", store))


def methodology_text() -> list[tuple[str, str]]:
    return [("Mechanistic score", "M(H,D) = #{c: label(c,D)=1} / #{c: label(c,D) in {0,1}}. Unavailable (not zero) when no compound is labelled."),
            ("Research risk", "R(H,D) = (1/|C(H)|) Σ p(c,D), p = out-of-fold Random Forest probability of the rule label. Every compound counts equally."),
            ("Percentile", "Share of the 20 scoped herbs whose R for the drug is ≤ this herb's R."),
            ("Formulation", "R(F,D) = Σ w_h R(h,D); re-weighting minimises this subject to share bounds. A linear proxy, not dosing advice."),
            ("Leakage control", "Label-defining CYP edges are masked from the graph the models see; splits are cold-compound, cold-herb and cold-drug.")]


def pair_pdf(store: DataStore, herb_id: str, drug_id: str) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    from app.routers.health import _git_commit
    from app.services.provenance import provenance
    a = svc.analyze(store, herb_id, drug_id)
    st = getSampleStyleSheet()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, title=f"{a['herb']['name']} + {a['drug']['name']}", leftMargin=40, rightMargin=40, topMargin=40, bottomMargin=40)
    f = lambda v, n=3: "unavailable" if v is None else f"{v:.{n}f}"
    prov = provenance()
    S = [Paragraph(config.APP_NAME, st["Title"]), Paragraph(f"{a['herb']['name']} ({a['herb']['common']}) with {a['drug']['name']}", st["Heading2"]),
         Paragraph(f"<b>{config.NOTICE}</b>", st["BodyText"]), Spacer(1, 8)]
    scores = [["Concept", "Value", "Meaning"],
              ["Mechanistic score", f(a["mechanistic"]["value"]), a["math"]["mechanistic"]],
              ["Research risk", f(a["research_risk"]["value"]), a["math"]["research_risk"]],
              ["Percentile", f(a["percentile"]["value"], 2), a["math"]["percentile"]],
              ["Evidence (curated set)", a["evidence"]["status"].replace("_", " "), f"{len(a['evidence']['records'])} record(s)"],
              ["Uncertainty (bootstrap CI of herb mean)", "unavailable" if not a["uncertainty"]["ci95"] else f"{a['uncertainty']['ci95'][0]:.3f} to {a['uncertainty']['ci95'][1]:.3f}", "dispersion across compounds, not clinical confidence"]]
    t = Table(scores, colWidths=[150, 90, 280])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f4d3a")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("GRID", (0, 0), (-1, -1), 0.4, colors.grey), ("FONTSIZE", (0, 0), (-1, -1), 8), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    S += [t, Spacer(1, 8), Paragraph("Top contributing compounds", st["Heading3"])]
    rows = [["Compound", "Label", "Enzymes", "p"]] + [[Paragraph(c["name"][:70], st["BodyText"]), c["label_name"], ", ".join(c["shared_enzymes"]), f(c["p"], 3)] for c in a["compounds"][:12]]
    t2 = Table(rows, colWidths=[260, 60, 130, 50])
    t2.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.3, colors.lightgrey), ("FONTSIZE", (0, 0), (-1, -1), 7)]))
    S += [t2, Spacer(1, 8), Paragraph("Evidence provenance", st["Heading3"])]
    for e in a["evidence"]["records"]:
        S.append(Paragraph(f"PMID {e['pmid']} ({e['category'].replace('_', ' ')}, confidence {e['confidence']}): {e['citation']}. {e['finding']}", st["BodyText"]))
    if not a["evidence"]["records"]:
        S.append(Paragraph("No study for this pair in the curated gold set (this does not mean none exists).", st["BodyText"]))
    S += [Paragraph("Missing information", st["Heading3"])] + [Paragraph("• " + m, st["BodyText"]) for m in a["missing_information"]]
    S += [Paragraph("Limitations", st["Heading3"])] + [Paragraph("• " + m, st["BodyText"]) for m in a["limitations"]]
    S += [Paragraph("Methodology", st["Heading3"])] + [Paragraph(f"<b>{k}.</b> {v}", st["BodyText"]) for k, v in methodology_text()]
    S += [Paragraph("Versions", st["Heading3"]), Paragraph(f"App {config.APP_VERSION}; code commit {_git_commit()}; data source: {prov['source']}. {prov['description']}", st["BodyText"]),
          Paragraph(LICENCE_NOTE, st["BodyText"])]
    doc.build(S)
    return buf.getvalue()
