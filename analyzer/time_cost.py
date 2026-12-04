"""Étape 6 : temps gagné par l'IA comparé au temps de correction (journal de prompts + validation humaine)."""
import argparse
import json
from collections import defaultdict
from pathlib import Path


def mmss(seconds: float) -> str:
    return f"{int(seconds // 60)} min {int(seconds % 60):02d} s"


def main():
    parser = argparse.ArgumentParser(description="Temps gagné contre temps de correction")
    parser.add_argument("--journal", default="reports/journal_prompts.jsonl")
    parser.add_argument("--validation", default="reports/validation_humaine_ollama_qwen2.5_3b.json")
    parser.add_argument("--validation-s", type=float, required=True,
                        help="Durée chronométrée de la validation humaine, en secondes")
    parser.add_argument("--manuel-s", type=float,
                        help="Durée chronométrée de la rédaction manuelle, en secondes (facultatif)")
    args = parser.parse_args()

    calls = [json.loads(l) for l in Path(args.journal).read_text().splitlines() if l.strip()]
    by_version = defaultdict(lambda: {"appels": 0, "duree_s": 0.0, "tok_in": 0, "tok_out": 0})
    for c in calls:
        v = "v2" if c["version_prompt"].startswith("v2") else c["version_prompt"]
        by_version[v]["appels"] += 1
        by_version[v]["duree_s"] += c.get("duree_s") or 0
        by_version[v]["tok_in"] += c.get("tokens_entree") or 0
        by_version[v]["tok_out"] += c.get("tokens_sortie") or 0

    print("=== Temps machine de l'IA (journal de prompts) ===")
    print(f"{'Prompt':14} {'Appels':>7} {'Rapports':>9} {'Temps moyen / rapport':>22} {'Tokens / rapport':>18}")
    for v, d in by_version.items():
        reports = max(d["appels"] // 6 if v == "v2" else d["appels"], 1)   # v2 = 5 endpoints + 1 synthèse
        print(f"{v:14} {d['appels']:>7} {reports:>9} {mmss(d['duree_s'] / reports):>22} "
              f"{(d['tok_in'] + d['tok_out']) // reports:>18}")

    s = json.loads(Path(args.validation).read_text())
    concl = list(s["conclusions"].values())
    gl, rec = s["goulots"], s["recommandations"]
    ia_rec = [r for r in rec if r["statut"] != "ajoutee"]
    print("\n=== Corrections humaines du brouillon (prompt v1) ===")
    print(f"Conclusions corrigées                 : {sum(e['statut'] == 'corrigee' for e in concl)} / {len(concl)}")
    print(f"Goulots corrigés ou rejetés           : {sum(g['statut'] != 'validee' for g in gl)} / {len(gl)} "
          f"(+ {len(s['goulots_ajoutes'])} ajouté(s))")
    print(f"Recommandations corrigées ou rejetées : {sum(r['statut'] != 'validee' for r in ia_rec)} / {len(ia_rec)} "
          f"(+ {sum(r['statut'] == 'ajoutee' for r in rec)} ajoutée(s))")
    print(f"Résumé                                : {s['resume']['statut']}")

    v1 = by_version.get("v1")
    machine = v1["duree_s"] / max(v1["appels"], 1) if v1 else 0
    print("\n=== Bilan pour un rapport (prompt v1) ===")
    print(f"Temps machine (sans intervention humaine) : {mmss(machine)}")
    print(f"Temps humain de validation et correction  : {mmss(args.validation_s)}")
    if args.manuel_s:
        gain = args.manuel_s - args.validation_s
        print(f"Temps humain de rédaction manuelle         : {mmss(args.manuel_s)}")
        print(f"Temps humain gagné                         : {mmss(gain) if gain >= 0 else '-' + mmss(-gain)} "
              f"({100 * gain / args.manuel_s:.0f} % du temps manuel)")
    else:
        print("Rédaction manuelle non chronométrée : relancer avec --manuel-s <secondes>")


if __name__ == "__main__":
    main()
