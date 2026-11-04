"""Étape 9 : résumé Markdown de la détection de régressions, pour la CI."""
import argparse
import json
import os
from pathlib import Path

ICON = {"REGRESSION": "🔴", "REGRESSION_PROBABLE": "🟠", "NON_CONCLUANT": "🟡",
        "INSUFFISANT": "⚪", "AMELIORATION": "🟢", "AMELIORATION_PROBABLE": "🟢", "STABLE": "🔵"}


def fmt(v, suffix=""):
    return "-" if v is None else f"{v}{suffix}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--comparison", required=True)
    parser.add_argument("--baseline", default="v1")
    parser.add_argument("--candidate", default="v2")
    parser.add_argument("--ai-validation", help="validation_auto_*.json (facultatif)")
    parser.add_argument("--fail-on-probable", action="store_true")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    eps = json.loads(Path(args.comparison).read_text())["endpoints"]
    regs = [k for k, e in eps.items() if e["verdict"] == "REGRESSION"]
    probs = [k for k, e in eps.items() if e["verdict"] == "REGRESSION_PROBABLE"]
    failed = bool(regs) or (args.fail_on_probable and bool(probs))

    L = [f"## Performance : {args.baseline} → {args.candidate}", "",
         f"**Décision : {'❌ ÉCHEC' if failed else '✅ SUCCÈS'}**"
         + (f" — régression(s) : {', '.join(regs)}" if regs else "")
         + (f" — à surveiller : {', '.join(probs)}" if probs else ""), "",
         "| Endpoint | Verdict | p50 (ms) | p90 (ms) | IC95 Δp90 | Erreurs |",
         "|---|---|---|---|---|---|"]
    for label, e in eps.items():
        lat, err = e.get("latence", {}), e.get("erreurs", {})
        ci = lat.get("ic95_delta_p90_pct")
        L.append(
            f"| {label} | {ICON.get(e['verdict'], '')} {e['verdict']} "
            f"| {fmt(lat.get('p50_v1'))} → {fmt(lat.get('p50_v2'))} ({fmt(lat.get('delta_p50_pct'), ' %')}) "
            f"| {fmt(lat.get('p90_v1'))} → {fmt(lat.get('p90_v2'))} ({fmt(lat.get('delta_p90_pct'), ' %')}) "
            f"| {f'[{ci[0]} ; {ci[1]}]' if ci else '-'} "
            f"| {fmt(err.get('errors_v1'))} → {fmt(err.get('errors_v2'))} (p = {fmt(err.get('fisher_p'))}) |")
    L += ["", "Règles : échec si un endpoint est en `REGRESSION` (écart ≥ 10 % fiable par bootstrap, "
          "p < 0,01, effet non négligeable). `REGRESSION_PROBABLE` = avertissement."]

    if args.ai_validation and Path(args.ai_validation).exists():
        a = json.loads(Path(args.ai_validation).read_text())["resume"]
        L += ["", "### Brouillon de rapport IA", "",
              f"- Modèle : {a['modele']}",
              f"- Score contre la grille attendue : {a['score']} ({a['score_pct']} %)",
              f"- Chiffres inventés : {a['chiffres_inventes']} — contradictions : {a['contradictions']}",
              f"- Taux de recopie des verdicts statistiques : {a['taux_recopie_verdict_statistique_pct']} %",
              "", "⚠️ Ce rapport est un **brouillon** : il doit être validé par un humain avant diffusion."]

    md = "\n".join(L) + "\n"
    Path(args.out).write_text(md)
    print(md)

    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(md)
    if os.getenv("GITHUB_ACTIONS") == "true":
        for k in regs:
            print(f"::error title=Régression de performance::{k}")
        for k in probs:
            print(f"::warning title=Régression probable::{k}")


if __name__ == "__main__":
    main()
