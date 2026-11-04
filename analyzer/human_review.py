"""Étape 7.3 : validation humaine des conclusions de l'IA, puis génération du rapport final validé.

Usage :
  python analyzer/human_review.py review reports/rapport_ia_XXX.json
  python analyzer/human_review.py render reports/rapport_ia_XXX.json
"""
import argparse
import json
from datetime import datetime
from pathlib import Path

CLASSES = ["REGRESSION", "REGRESSION_PROBABLE", "REGRESSION_INDUITE",
           "AMELIORATION", "AMELIORATION_PROBABLE", "STABLE", "NON_CONCLUANT"]
STATUS_ICON = {"validee": "✅ validée", "corrigee": "✏️ corrigée", "rejetee": "❌ rejetée",
               "ajoutee": "➕ ajoutée"}


# ----------------------------------------------------------------- saisie
def ask_choice(prompt: str, choices: list[str]) -> str:
    while True:
        v = input(prompt).strip().lower()
        if v in choices:
            return v
        print(f"    Réponse attendue : {' / '.join(choices)}")


def ask_text(prompt: str, required: bool = True, default: str | None = None) -> str:
    while True:
        v = input(prompt).strip()
        if v:
            return v
        if default is not None:
            return default
        if not required:
            return ""
        print("    Ce champ est obligatoire.")


def ask_class(current: str) -> str:
    for i, c in enumerate(CLASSES, 1):
        print(f"      {i}. {c}")
    while True:
        v = input(f"    Classification [1-{len(CLASSES)}, Entrée = garder {current}] : ").strip()
        if not v:
            return current
        if v.isdigit() and 1 <= int(v) <= len(CLASSES):
            return CLASSES[int(v) - 1]
        print("    Numéro invalide.")


def ask_bool(prompt: str, current: bool) -> bool:
    v = ask_choice(f"{prompt} [o/n, Entrée = garder {'oui' if current else 'non'}] : ", ["o", "n", ""])
    return current if v == "" else v == "o"


# ----------------------------------------------------------------- fichiers
def paths(rapport_path: str) -> tuple[Path, Path, Path]:
    p = Path(rapport_path)
    slug = p.stem.replace("rapport_ia_", "")
    return (p.parent / f"validation_humaine_{slug}.json",
            p.parent / f"validation_auto_{slug}.json",
            p.parent / f"rapport_final_valide_{slug}.md")


def save(state: dict, path: Path) -> None:
    path.write_text(json.dumps(state, indent=2, ensure_ascii=False))


# ----------------------------------------------------------------- relecture
def review(rapport_path: str) -> None:
    state_path, auto_path, _ = paths(rapport_path)
    data = json.loads(Path(rapport_path).read_text())
    report, meta = data["rapport"], data["meta"]
    digest = json.loads((Path(rapport_path).parent / "digest.json").read_text())
    auto = json.loads(auto_path.read_text())["details"] if auto_path.exists() else {}

    if state_path.exists():
        state = json.loads(state_path.read_text())
        print(f"Reprise de la validation enregistrée dans {state_path}\n")
    else:
        state = {"rapport_ia": rapport_path, "modele": f"{meta['fournisseur']} / {meta['modele']}",
                 "validateur": ask_text("Nom du ou des validateurs : "),
                 "debut": datetime.now().strftime("%Y-%m-%d %H:%M"),
                 "conclusions": {}, "goulots": [], "goulots_ajoutes": [],
                 "recommandations": [], "resume": None}
        save(state, state_path)

    # --- conclusions par endpoint
    for c in report["conclusions"]:
        label = c["endpoint"]
        if label in state["conclusions"]:
            continue
        stat = digest["endpoints"][label]["verdict_statistique"]
        print("=" * 78)
        print(f"ENDPOINT : {label}")
        print(f"  Classification IA   : {c['classification']}   (verdict statistique : {stat})")
        print(f"  Goulot              : {'oui' if c['est_goulot'] else 'non'}")
        print(f"  Cause racine        : {c['cause_racine']}")
        print(f"  Confiance           : {c['confiance']}")
        print(f"  Justification       : {c['justification']}")
        print(f"  Chiffres cités      : {', '.join(c['chiffres_cites'])}")
        for k in ("constats_v1", "constats_v2"):
            for f in digest["endpoints"][label][k]:
                print(f"  Donnée {k[-2:]}           : {f}")
        a = auto.get(label, {})
        for x in a.get("contradictions", []):
            print(f"  ⚠ ALERTE            : {x}")
        if a.get("chiffres_inventes"):
            print(f"  ⚠ CHIFFRES INVENTÉS : {a['chiffres_inventes']}")

        d = ask_choice("\n  Décision : [v]alider / [c]orriger : ", ["v", "c"])
        entry = {"ia": c, "statut": "validee", "final": dict(c), "commentaire": ""}
        if d == "c":
            f = entry["final"]
            f["classification"] = ask_class(c["classification"])
            f["est_goulot"] = ask_bool("    Goulot ?", c["est_goulot"])
            f["cause_racine"] = ask_text(f"    Cause racine [Entrée = garder '{c['cause_racine']}'] : ",
                                         default=c["cause_racine"])
            f["justification"] = ask_text("    Justification corrigée [Entrée = garder] : ",
                                          default=c["justification"])
            entry["statut"] = "corrigee"
            entry["commentaire"] = ask_text("    Motif de la correction (obligatoire) : ")
        else:
            entry["commentaire"] = ask_text("    Commentaire (facultatif) : ", required=False)
        state["conclusions"][label] = entry
        save(state, state_path)

    # --- goulots principaux
    if not state["goulots"]:
        print("=" * 78 + "\nGOULOTS PRINCIPAUX proposés par l'IA")
        for g in report["goulots_principaux"]:
            print(f"\n  {g['endpoint']} : {g['explication']}")
            d = ask_choice("  Décision : [v]alider / [r]ejeter / [c]orriger : ", ["v", "r", "c"])
            item = {"ia": g, "final": dict(g), "statut": {"v": "validee", "r": "rejetee", "c": "corrigee"}[d]}
            if d == "c":
                item["final"]["explication"] = ask_text("    Explication corrigée : ")
            item["commentaire"] = ask_text("    Commentaire" + (" (obligatoire) : " if d != "v" else " (facultatif) : "),
                                           required=(d != "v"))
            state["goulots"].append(item)
        while ask_choice("\n  Ajouter un goulot oublié par l'IA ? [o/n] : ", ["o", "n"]) == "o":
            state["goulots_ajoutes"].append({
                "endpoint": ask_text("    Endpoint : "),
                "explication": ask_text("    Explication : "),
                "statut": "ajoutee"})
        save(state, state_path)

    # --- recommandations
    if not state["recommandations"]:
        print("=" * 78 + "\nRECOMMANDATIONS proposées par l'IA")
        for r in report["recommandations"]:
            print(f"\n  [{r['priorite']}] {r['endpoint']} : {r['action']}")
            d = ask_choice("  Décision : [v]alider / [r]ejeter / [c]orriger : ", ["v", "r", "c"])
            item = {"ia": r, "final": dict(r), "statut": {"v": "validee", "r": "rejetee", "c": "corrigee"}[d]}
            if d == "c":
                item["final"]["action"] = ask_text("    Action corrigée (concrète) : ")
                item["final"]["endpoint"] = ask_text(f"    Endpoint [Entrée = '{r['endpoint']}'] : ",
                                                     default=r["endpoint"])
                item["final"]["priorite"] = ask_choice("    Priorité [haute/moyenne/basse] : ",
                                                       ["haute", "moyenne", "basse"])
            item["commentaire"] = ask_text("    Commentaire" + (" (obligatoire) : " if d != "v" else " (facultatif) : "),
                                           required=(d != "v"))
            state["recommandations"].append(item)
        while ask_choice("\n  Ajouter une recommandation ? [o/n] : ", ["o", "n"]) == "o":
            state["recommandations"].append({"ia": None, "statut": "ajoutee", "commentaire": "", "final": {
                "action": ask_text("    Action : "),
                "endpoint": ask_text("    Endpoint : "),
                "priorite": ask_choice("    Priorité [haute/moyenne/basse] : ", ["haute", "moyenne", "basse"])}})
        save(state, state_path)

    # --- résumé
    if state["resume"] is None:
        print("=" * 78 + f"\nRÉSUMÉ proposé par l'IA :\n  {report['resume_executif']}")
        d = ask_choice("  [g]arder / [r]éécrire : ", ["g", "r"])
        state["resume"] = {"ia": report["resume_executif"],
                           "final": report["resume_executif"] if d == "g" else ask_text("  Nouveau résumé : "),
                           "statut": "validee" if d == "g" else "corrigee"}
        state["fin"] = datetime.now().strftime("%Y-%m-%d %H:%M")
        save(state, state_path)

    print(f"\nValidation terminée et enregistrée : {state_path}")
    print(f"Générez le rapport final : python analyzer/human_review.py render {rapport_path}")


# ----------------------------------------------------------------- rapport final
def render(rapport_path: str) -> None:
    state_path, auto_path, out_path = paths(rapport_path)
    s = json.loads(state_path.read_text())
    if s.get("resume") is None:
        raise SystemExit("Validation incomplète : relancez la commande review.")
    auto = json.loads(auto_path.read_text())["resume"] if auto_path.exists() else None

    concl = s["conclusions"]
    n_val = sum(1 for e in concl.values() if e["statut"] == "validee")
    n_cor = sum(1 for e in concl.values() if e["statut"] == "corrigee")
    goul = [g for g in s["goulots"] if g["statut"] != "rejetee"] + s["goulots_ajoutes"]
    recos = [r for r in s["recommandations"] if r["statut"] != "rejetee"]

    L = ["# Rapport de performance v1 → v2 — version validée", "",
         f"> Brouillon rédigé par IA ({s['modele']}), **validé par : {s['validateur']}** "
         f"le {s.get('fin', '?')}.", "",
         "## Bilan de la validation", "",
         f"- Conclusions par endpoint : **{n_val} validées**, **{n_cor} corrigées** sur {len(concl)}",
         f"- Goulots : {sum(g['statut'] == 'validee' for g in s['goulots'])} validés, "
         f"{sum(g['statut'] == 'corrigee' for g in s['goulots'])} corrigés, "
         f"{sum(g['statut'] == 'rejetee' for g in s['goulots'])} rejetés, "
         f"{len(s['goulots_ajoutes'])} ajoutés",
         f"- Recommandations : {sum(r['statut'] == 'validee' for r in s['recommandations'])} validées, "
         f"{sum(r['statut'] == 'corrigee' for r in s['recommandations'])} corrigées, "
         f"{sum(r['statut'] == 'rejetee' for r in s['recommandations'])} rejetées, "
         f"{sum(r['statut'] == 'ajoutee' for r in s['recommandations'])} ajoutées"]
    if auto:
        L += [f"- Contrôle automatique du brouillon : score {auto['score']} ({auto['score_pct']} %), "
              f"{auto['chiffres_inventes']} chiffre(s) inventé(s), {auto['contradictions']} contradiction(s), "
              f"taux de recopie des verdicts statistiques {auto['taux_recopie_verdict_statistique_pct']} %"]

    L += ["", "## Résumé", "", s["resume"]["final"], "",
          "## Conclusions par endpoint", "",
          "| Endpoint | Classification | Goulot | Cause racine | Statut |", "|---|---|---|---|---|"]
    for label, e in concl.items():
        f = e["final"]
        L.append(f"| {label} | {f['classification']} | {'oui' if f['est_goulot'] else 'non'} | "
                 f"{f['cause_racine']} | {STATUS_ICON[e['statut']]} |")
    L.append("")
    for label, e in concl.items():
        L += [f"### {label} — {STATUS_ICON[e['statut']]}", "", e["final"]["justification"], ""]
        if e["statut"] == "corrigee":
            ia = e["ia"]
            L += [f"> **Conclusion initiale de l'IA :** {ia['classification']}, cause « {ia['cause_racine']} ». "
                  f"{ia['justification']}", ">", f"> **Motif de la correction :** {e['commentaire']}", ""]
        elif e["commentaire"]:
            L += [f"> Commentaire du validateur : {e['commentaire']}", ""]

    L += ["## Goulots d'étranglement", ""]
    for g in goul:
        note = f" _(validateur : {g['commentaire']})_" if g.get("commentaire") else ""
        L.append(f"- **{g['final']['endpoint'] if 'final' in g else g['endpoint']}** : "
                 f"{g['final']['explication'] if 'final' in g else g['explication']} "
                 f"— {STATUS_ICON[g['statut']]}{note}")

    L += ["", "## Recommandations", ""]
    for r in recos:
        f = r["final"]
        L.append(f"- [{f['priorite']}] **{f['endpoint']}** : {f['action']} — {STATUS_ICON[r['statut']]}")

    rejected = [x for x in s["goulots"] + s["recommandations"] if x["statut"] == "rejetee"]
    if rejected:
        L += ["", "## Annexe : propositions de l'IA rejetées", ""]
        for x in rejected:
            txt = x["ia"].get("explication") or x["ia"].get("action")
            L.append(f"- « {txt} » — motif : {x['commentaire']}")

    out_path.write_text("\n".join(L) + "\n")
    print(f"Rapport final validé : {out_path}")


def main():
    parser = argparse.ArgumentParser(description="Validation humaine du rapport IA")
    parser.add_argument("action", choices=["review", "render"])
    parser.add_argument("rapport", help="reports/rapport_ia_*.json")
    args = parser.parse_args()
    review(args.rapport) if args.action == "review" else render(args.rapport)


if __name__ == "__main__":
    main()
