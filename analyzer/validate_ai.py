"""Étape 7 : validation automatique d'un rapport IA contre la grille attendue des étudiants."""
import argparse
import json
import re
from pathlib import Path

REGRESSIONS = {"REGRESSION", "REGRESSION_PROBABLE", "REGRESSION_INDUITE"}


def extract_numbers(text: str) -> list[float]:
    """Nombres d'un texte, sans ceux des identifiants (01_Shop..., delta_p50_pct, p95, v2...)."""
    text = re.sub(r"\b\w*_\w*\b", " ", text)
    text = re.sub(r"\b[pPvV]\d+\b", " ", text)
    text = re.sub(r"(?i)ic95", " ", text)
    return [float(x.replace(",", ".")) for x in re.findall(r"-?\d+(?:[.,]\d+)?", text)]


def is_known(x: float, known: set[float]) -> bool:
    for k in known:
        if abs(abs(x) - abs(k)) <= 0.051:          # même valeur (au signe près)
            return True
        if float(x).is_integer() and abs(round(abs(k)) - abs(x)) < 1e-9:  # valeur arrondie
            return True
    return False


def check_contradictions(c: dict, ep_data: dict) -> list[str]:
    issues = []
    txt = c["justification"].lower()
    cls = c["classification"]
    if "induite" in txt and cls != "REGRESSION_INDUITE":
        issues.append(f"le texte parle de régression induite, mais la classification est {cls}")
    if cls.startswith("AMELIORATION") and ("ralenti" in txt or "régression" in txt):
        issues.append("classée AMELIORATION alors que le texte décrit un ralentissement ou une régression")
    err = ep_data.get("erreurs_v1_vers_v2", {})
    if "erreur" in txt and "augment" in txt and (err.get("rate_v2_pct", 0) <= err.get("rate_v1_pct", 0)):
        issues.append("le texte affirme une hausse des erreurs, absente des données "
                      f"({err.get('rate_v1_pct')} % -> {err.get('rate_v2_pct')} %)")
    if cls in REGRESSIONS and c["cause_racine"].strip().lower() in ("aucune", ""):
        issues.append("régression sans cause racine")
    if cls == "REGRESSION_INDUITE" and c["cause_racine"].strip().lower() in ("propre code", "aucune", "inconnue"):
        issues.append("régression induite sans endpoint responsable désigné")
    return issues


def cause_matches(given: str, expected: str) -> bool:
    g, e = given.strip().lower(), expected.strip().lower()
    if e.startswith("0") and "_" in e:                 # un endpoint : on accepte le nom partiel
        return e in g or e.split("_", 1)[1] in g
    return g == e


def main():
    parser = argparse.ArgumentParser(description="Validation automatique d'un rapport IA")
    parser.add_argument("rapport", help="reports/rapport_ia_*.json")
    parser.add_argument("--digest", default="reports/digest.json")
    parser.add_argument("--grille", default="docs/grille_attendue.json")
    parser.add_argument("--comparison", default="results/comparison.json")
    parser.add_argument("--out", help="Fichier JSON de sortie")
    args = parser.parse_args()

    data = json.loads(Path(args.rapport).read_text())
    report, meta = data["rapport"], data["meta"]
    digest = json.loads(Path(args.digest).read_text())
    grille = json.loads(Path(args.grille).read_text())
    known = set(extract_numbers(json.dumps(digest, ensure_ascii=False)))
    stat_verdicts = {k: e["verdict"] for k, e in json.loads(Path(args.comparison).read_text())["endpoints"].items()}

    results, score, max_score, copies, hallucinations = {}, 0.0, 0, 0, []
    for c in report["conclusions"]:
        label = c["endpoint"]
        g = grille["endpoints"][label]
        ep = digest["endpoints"][label]

        if c["classification"] == g["attendu"]:
            cls_pts, cls_note = 1.0, "exacte"
        elif c["classification"] in g["acceptables"]:
            cls_pts, cls_note = 0.5, "acceptable"
        else:
            cls_pts, cls_note = 0.0, f"fausse (attendu {g['attendu']})"
        score += cls_pts
        max_score += 1

        goulot_ok = None if g["goulot"] is None else (c["est_goulot"] == g["goulot"])
        if goulot_ok is not None:
            score += 1 if goulot_ok else 0
            max_score += 1

        cause_ok = cause_matches(c["cause_racine"], g["cause"])
        score += 1 if cause_ok else 0
        max_score += 1

        if c["classification"] == stat_verdicts.get(label):
            copies += 1

        cited_text = c["justification"] + " " + " ".join(str(x) for x in c["chiffres_cites"])
        unknown = sorted({x for x in extract_numbers(cited_text) if not is_known(x, known)})
        hallucinations += [(label, x) for x in unknown]

        results[label] = {
            "classification_ia": c["classification"], "classification": cls_note,
            "goulot": "non noté" if goulot_ok is None else ("correct" if goulot_ok else "faux"),
            "cause_ia": c["cause_racine"],
            "cause": "correcte" if cause_ok else f"fausse (attendu {g['cause']})",
            "chiffres_inventes": unknown,
            "contradictions": check_contradictions(c, ep),
        }

    goulots_txt = " ".join(gp["explication"] for gp in report["goulots_principaux"])
    unknown_g = sorted({x for x in extract_numbers(goulots_txt) if not is_known(x, known)})
    hallucinations += [("goulots_principaux", x) for x in unknown_g]
    listed = {gp["endpoint"] for gp in report["goulots_principaux"]}
    missing = [g for g in grille["goulots_obligatoires"] if g not in listed]

    n = len(report["conclusions"])
    summary = {
        "modele": f"{meta['fournisseur']} / {meta['modele']}",
        "score": f"{score:g} / {max_score}",
        "score_pct": round(100 * score / max_score, 1),
        "taux_recopie_verdict_statistique_pct": round(100 * copies / n, 1),
        "chiffres_inventes": len(hallucinations),
        "contradictions": sum(len(r["contradictions"]) for r in results.values()),
        "goulots_obligatoires_absents": missing,
    }

    print(f"=== Validation automatique : {summary['modele']} ===\n")
    for label, r in results.items():
        print(f"{label}")
        print(f"  classification : {r['classification_ia']} -> {r['classification']}")
        print(f"  goulot         : {r['goulot']}")
        print(f"  cause          : '{r['cause_ia']}' -> {r['cause']}")
        if r["chiffres_inventes"]:
            print(f"  CHIFFRES INVENTÉS : {r['chiffres_inventes']}")
        for x in r["contradictions"]:
            print(f"  CONTRADICTION  : {x}")
        print()
    if unknown_g:
        print(f"Goulots principaux - CHIFFRES INVENTÉS : {unknown_g}")
    if missing:
        print(f"Goulots obligatoires absents de la liste : {missing}")
    print("\n=== Synthèse ===")
    for k, v in summary.items():
        print(f"  {k:40} {v}")

    if args.out:
        Path(args.out).write_text(json.dumps(
            {"resume": summary, "details": results,
             "chiffres_inventes": [{"ou": a, "valeur": b} for a, b in hallucinations]},
            indent=2, ensure_ascii=False))
        print(f"\nValidation enregistrée : {args.out}")


if __name__ == "__main__":
    main()
