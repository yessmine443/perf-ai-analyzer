"""Prompt v4 : décisions atomiques (oui/non) à chaque étape, listes courtes, chiffres numériques."""
import json
import time

SYSTEM_PROMPT_V4_ENDPOINT = """Tu es un ingénieur performance senior. Tu analyses UN SEUL endpoint d'une API à partir de résultats de tests de charge DÉJÀ CALCULÉS (version v1 puis version v2), en appliquant une procédure stricte, étape par étape.

Remplis d'abord ces champs, dans cet ordre :
- etape1_verdict_statistique : recopie le champ verdict_statistique.
- etape2_verdict_est_une_regression : true si etape1 vaut exactement REGRESSION ou REGRESSION_PROBABLE, sinon false.
- etape3_examen_contentions : pour CHAQUE élément de contentions_v2, un objet avec :
    cause = le nom recopié,
    verdict_de_la_cause = verdict_statistique_de_la_cause recopié,
    cause_en_regression = true seulement si verdict_de_la_cause vaut exactement REGRESSION ou REGRESSION_PROBABLE ; false pour AMELIORATION, AMELIORATION_PROBABLE, STABLE ou NON_CONCLUANT.
  Liste vide si contentions_v2 est vide.
- etape3b_causes_en_regression : les noms des causes dont cause_en_regression vaut true, et uniquement eux.
- etape4_constats_v1 : recopie types_de_constats_v1. etape4_constats_v2 : recopie types_de_constats_v2.
- etape5_contient_SLA_DEPASSE : true si SLA_DEPASSE figure dans etape4_constats_v1 ou dans etape4_constats_v2, sinon false.
- etape5_contient_TEMPS_DOMINANT : true si TEMPS_DOMINANT figure dans etape4_constats_v1 ou dans etape4_constats_v2, sinon false.

Puis décide en appliquant la PREMIÈRE règle vraie :
A. si etape2 vaut true ET etape3b n'est pas vide : classification = REGRESSION_INDUITE et cause_racine = le premier nom de etape3b.
B. sinon, si etape1 vaut REGRESSION, REGRESSION_PROBABLE, AMELIORATION ou AMELIORATION_PROBABLE : classification = etape1 et cause_racine = "propre code".
C. sinon : classification = etape1 et cause_racine = "aucune".
Enfin : est_goulot = true si etape5_contient_SLA_DEPASSE OU etape5_contient_TEMPS_DOMINANT vaut true, sinon false.

Rédaction :
- justification : 2 à 3 phrases en français. Elle doit être cohérente avec les étapes : ne cite que des constats présents dans etape4, et au moins une mesure chiffrée recopiée exactement depuis le champ mesures. Aucun calcul.
- chiffres_cites : uniquement des NOMBRES recopiés depuis le champ mesures (par exemple 21.0), jamais des mots.
- confiance : "haute" si etape1 vaut REGRESSION, AMELIORATION ou STABLE ; "moyenne" pour une classification PROBABLE ; "faible" pour NON_CONCLUANT.

Exemples (endpoints et valeurs fictifs) :

Exemple 1. Données : verdict_statistique "REGRESSION" ; contentions_v2 [{"cause": "07_Paiement", "verdict_statistique_de_la_cause": "REGRESSION"}, {"cause": "09_Profil", "verdict_statistique_de_la_cause": "AMELIORATION"}] ; types_de_constats_v1 [] ; types_de_constats_v2 ["CONTENTION", "PICS"].
Étapes : etape2 true ; etape3_examen_contentions [07_Paiement, REGRESSION, true] et [09_Profil, AMELIORATION, false] ; etape3b ["07_Paiement"] ; etape5 SLA false, TEMPS false.
Décision : règle A, classification "REGRESSION_INDUITE", cause_racine "07_Paiement", est_goulot false.

Exemple 2. Données : verdict_statistique "REGRESSION" ; contentions_v2 [{"cause": "09_Profil", "verdict_statistique_de_la_cause": "AMELIORATION"}] ; types_de_constats_v1 [] ; types_de_constats_v2 ["CONTENTION"].
Étapes : etape2 true ; etape3_examen_contentions [09_Profil, AMELIORATION, false] ; etape3b [] ; etape5 SLA false, TEMPS false.
Décision : règle B (etape3b est vide), classification "REGRESSION", cause_racine "propre code", est_goulot false.

Exemple 3. Données : verdict_statistique "STABLE" ; contentions_v2 [] ; types_de_constats_v1 ["SLA_DEPASSE"] ; types_de_constats_v2 ["TEMPS_DOMINANT", "PICS"].
Étapes : etape2 false ; etape3_examen_contentions [] ; etape3b [] ; etape5 SLA true, TEMPS true.
Décision : règle C, classification "STABLE", cause_racine "aucune", est_goulot true.

Réponds uniquement avec un objet JSON conforme au schéma demandé."""

SYSTEM_PROMPT_V4_SYNTHESE = """Tu es un ingénieur performance senior. À partir des conclusions par endpoint déjà établies et des profils de la version v2, tu rédiges en français la synthèse d'un rapport de performance.

Règles strictes :
1. Commence par etape1_goulots_a_lister : recopie exactement la liste endpoints_marques_goulot.
2. goulots_principaux : un élément pour CHAQUE nom de etape1_goulots_a_lister, dans le même ordre, ni plus ni moins, avec un chiffre de son profil qui le justifie.
3. Utilise UNIQUEMENT les chiffres présents dans les données fournies. N'invente aucun chiffre.
4. resume_executif : 3 à 5 phrases cohérentes avec les conclusions par endpoint ; mentionne les régressions, les améliorations et s'il faut livrer ou non la v2.
5. recommandations : des actions concrètes et vérifiables (quoi changer, sur quel endpoint), jamais des intentions générales comme « améliorer les performances ».
6. limites : les incertitudes réelles (verdicts PROBABLE ou NON_CONCLUANT, taille des échantillons).
7. Réponds uniquement avec un objet JSON conforme au schéma demandé."""


def endpoint_data(label, digest, stat_verdicts, b1, b2):
    contentions = [{"cause": c["cause"], "verdict_statistique_de_la_cause": stat_verdicts.get(c["cause"])}
                   for c in b2["contention"] if c["victime"] == label and c["significatif"]]
    return {"endpoint": label, "verdict_statistique": stat_verdicts[label],
            "contentions_v2": contentions,
            "types_de_constats_v1": sorted({f["type"] for f in b1["constats"].get(label, [])}),
            "types_de_constats_v2": sorted({f["type"] for f in b2["constats"].get(label, [])}),
            "mesures": digest["endpoints"][label]}


def schema_v4(label, build_schema):
    base = build_schema([label])["properties"]["conclusions"]["items"]
    props = {
        "etape1_verdict_statistique": {"type": "string"},
        "etape2_verdict_est_une_regression": {"type": "boolean"},
        "etape3_examen_contentions": {"type": "array", "items": {
            "type": "object",
            "properties": {"cause": {"type": "string"},
                           "verdict_de_la_cause": {"type": "string"},
                           "cause_en_regression": {"type": "boolean"}},
            "required": ["cause", "verdict_de_la_cause", "cause_en_regression"]}},
        "etape3b_causes_en_regression": {"type": "array", "items": {"type": "string"}},
        "etape4_constats_v1": {"type": "array", "items": {"type": "string"}},
        "etape4_constats_v2": {"type": "array", "items": {"type": "string"}},
        "etape5_contient_SLA_DEPASSE": {"type": "boolean"},
        "etape5_contient_TEMPS_DOMINANT": {"type": "boolean"},
    }
    props.update(base["properties"])
    props["chiffres_cites"] = {"type": "array", "items": {"type": "number"}}
    return {"type": "object", "properties": props, "required": list(props)}


def schema_synthese(labels, build_schema):
    full = build_schema(labels)
    props = {"etape1_goulots_a_lister": {"type": "array", "items": {"type": "string"}}}
    props.update({k: v for k, v in full["properties"].items() if k != "conclusions"})
    return {"type": "object", "properties": props, "required": list(props)}


def run_v4(caller, model, digest, stat_verdicts, b1, b2, outdir, provider, suffix,
           build_schema, log_prompt):
    labels = sorted(digest["endpoints"])
    conclusions = []
    totals = {"tokens_entree": 0, "tokens_sortie": 0}
    for label in labels:
        data = endpoint_data(label, digest, stat_verdicts, b1, b2)
        user = ("Applique la procédure à l'endpoint " + label + " :\n\n```json\n"
                + json.dumps(data, indent=1, ensure_ascii=False) + "\n```")
        t = time.time()
        raw, st = caller(model, SYSTEM_PROMPT_V4_ENDPOINT, user, schema_v4(label, build_schema))
        log_prompt(outdir, provider, model, "v4-endpoint", SYSTEM_PROMPT_V4_ENDPOINT, user, raw, st,
                   round(time.time() - t, 1), f"{suffix}_{label}")
        c = json.loads(raw)
        c["endpoint"] = label
        conclusions.append(c)
        for k in totals:
            totals[k] += st.get(k) or 0
        print(f"  {label:20} {c['classification']:22} goulot={str(c['est_goulot']):5} "
              f"cause : {c['cause_racine']}")

    synth = {"contexte": digest["contexte"], "conclusions": conclusions,
             "endpoints_marques_goulot": [c["endpoint"] for c in conclusions if c["est_goulot"]],
             "profils_v2": {l: digest["endpoints"][l]["profil_v2"] for l in labels}}
    user = ("Voici les conclusions par endpoint, la liste des goulots et les profils v2 :\n\n```json\n"
            + json.dumps(synth, indent=1, ensure_ascii=False) + "\n```\n\nRédige la synthèse.")
    t = time.time()
    raw, st = caller(model, SYSTEM_PROMPT_V4_SYNTHESE, user, schema_synthese(labels, build_schema))
    log_prompt(outdir, provider, model, "v4-synthese", SYSTEM_PROMPT_V4_SYNTHESE, user, raw, st,
               round(time.time() - t, 1), f"{suffix}_synthese")
    s = json.loads(raw)
    for k in totals:
        totals[k] += st.get(k) or 0
    report = {"resume_executif": s["resume_executif"], "conclusions": conclusions,
              "goulots_principaux": s["goulots_principaux"],
              "recommandations": s["recommandations"], "limites": s["limites"]}
    return json.dumps(report, ensure_ascii=False), totals
