"""Prompt v3 : raisonnement guidé par étapes (champs intermédiaires), données pré-jointes, exemples."""
import json
import time

REGRESSIONS = {"REGRESSION", "REGRESSION_PROBABLE"}

SYSTEM_PROMPT_V3_ENDPOINT = """Tu es un ingénieur performance senior. Tu analyses UN SEUL endpoint d'une API à partir de résultats de tests de charge DÉJÀ CALCULÉS (version v1 puis version v2), en appliquant une procédure stricte.

Remplis d'abord ces champs, dans cet ordre :
- etape1_verdict_statistique : recopie le champ verdict_statistique.
- etape2_verdict_est_une_regression : true si etape1 vaut REGRESSION ou REGRESSION_PROBABLE, sinon false.
- etape3_causes_en_regression : la liste des "cause" de contentions_v2 dont verdict_statistique_de_la_cause vaut REGRESSION ou REGRESSION_PROBABLE (liste vide s'il n'y en a aucune).
- etape4_types_de_constats : recopie la liste types_de_constats.

Puis décide en appliquant la PREMIÈRE règle vraie :
A. si etape2 vaut true ET etape3 n'est pas vide : classification = REGRESSION_INDUITE et cause_racine = le premier nom de etape3.
B. sinon, si etape1 vaut REGRESSION, REGRESSION_PROBABLE, AMELIORATION ou AMELIORATION_PROBABLE : classification = etape1 et cause_racine = "propre code".
C. sinon : classification = etape1 et cause_racine = "aucune".
Enfin : est_goulot = true si etape4 contient SLA_DEPASSE ou TEMPS_DOMINANT, sinon false.

Rédaction :
- justification : 2 à 3 phrases en français qui expliquent la décision, avec au moins un chiffre recopié exactement depuis les mesures. N'invente aucun chiffre et ne fais aucun calcul.
- chiffres_cites : les chiffres utilisés, recopiés exactement.
- confiance : "haute" si etape1 vaut REGRESSION, AMELIORATION ou STABLE ; "moyenne" pour une classification PROBABLE ; "faible" pour NON_CONCLUANT.
- Un verdict PROBABLE ou NON_CONCLUANT ne doit jamais être présenté comme une certitude.

Exemples (endpoints et valeurs fictifs) :

Exemple 1. Données : verdict_statistique "REGRESSION" ; contentions_v2 [{"cause": "07_Paiement", "verdict_statistique_de_la_cause": "REGRESSION"}] ; types_de_constats ["CONTENTION", "PICS"].
Réponse : etape2 true ; etape3 ["07_Paiement"] ; règle A : classification "REGRESSION_INDUITE", cause_racine "07_Paiement" ; est_goulot false.

Exemple 2. Données : verdict_statistique "AMELIORATION" ; contentions_v2 [{"cause": "07_Paiement", "verdict_statistique_de_la_cause": "REGRESSION"}] ; types_de_constats ["CONTENTION"].
Réponse : etape2 false ; etape3 ["07_Paiement"] ; règle B : classification "AMELIORATION", cause_racine "propre code" ; est_goulot false.

Exemple 3. Données : verdict_statistique "STABLE" ; contentions_v2 [] ; types_de_constats ["SLA_DEPASSE", "TEMPS_DOMINANT"].
Réponse : etape2 false ; etape3 [] ; règle C : classification "STABLE", cause_racine "aucune" ; est_goulot true.

Réponds uniquement avec un objet JSON conforme au schéma demandé."""

SYSTEM_PROMPT_V3_SYNTHESE = """Tu es un ingénieur performance senior. À partir des conclusions par endpoint déjà établies et des profils de la version v2, tu rédiges en français la synthèse d'un rapport de performance.

Règles strictes :
1. Utilise UNIQUEMENT les chiffres présents dans les données fournies. N'invente aucun chiffre.
2. resume_executif : 3 à 5 phrases cohérentes avec les conclusions par endpoint ; mentionne les régressions, les améliorations et s'il faut livrer ou non la v2.
3. goulots_principaux : EXACTEMENT les endpoints de la liste endpoints_marques_goulot, ni plus ni moins, chacun avec un chiffre de son profil qui le justifie. Si la liste est vide, goulots_principaux est vide.
4. recommandations : des actions concrètes et vérifiables (quoi changer, sur quel endpoint), jamais des intentions générales comme « améliorer les performances ».
5. limites : les incertitudes réelles (verdicts PROBABLE ou NON_CONCLUANT, taille des échantillons).
6. Réponds uniquement avec un objet JSON conforme au schéma demandé."""


def endpoint_data(label, digest, stat_verdicts, b1, b2):
    """Données d'un endpoint, avec les contentions déjà jointes au verdict de leur cause."""
    contentions = [{"cause": c["cause"], "verdict_statistique_de_la_cause": stat_verdicts.get(c["cause"])}
                   for c in b2["contention"] if c["victime"] == label and c["significatif"]]
    types = sorted({f["type"] for f in b1["constats"].get(label, []) + b2["constats"].get(label, [])})
    return {"endpoint": label, "verdict_statistique": stat_verdicts[label],
            "contentions_v2": contentions, "types_de_constats": types,
            "mesures": digest["endpoints"][label]}


def schema_v3(label, build_schema):
    """Les champs d'étape sont placés AVANT les champs de décision : le modèle les écrit d'abord."""
    base = build_schema([label])["properties"]["conclusions"]["items"]
    props = {
        "etape1_verdict_statistique": {"type": "string"},
        "etape2_verdict_est_une_regression": {"type": "boolean"},
        "etape3_causes_en_regression": {"type": "array", "items": {"type": "string"}},
        "etape4_types_de_constats": {"type": "array", "items": {"type": "string"}},
    }
    props.update(base["properties"])
    return {"type": "object", "properties": props, "required": list(props)}


def schema_synthese(labels, build_schema):
    full = build_schema(labels)
    return {"type": "object",
            "properties": {k: v for k, v in full["properties"].items() if k != "conclusions"},
            "required": [k for k in full["required"] if k != "conclusions"]}


def run_v3(caller, model, digest, stat_verdicts, b1, b2, outdir, provider, suffix,
           build_schema, log_prompt):
    labels = sorted(digest["endpoints"])
    conclusions = []
    totals = {"tokens_entree": 0, "tokens_sortie": 0}
    for label in labels:
        data = endpoint_data(label, digest, stat_verdicts, b1, b2)
        user = ("Applique la procédure à l'endpoint " + label + " :\n\n```json\n"
                + json.dumps(data, indent=1, ensure_ascii=False) + "\n```")
        t = time.time()
        raw, st = caller(model, SYSTEM_PROMPT_V3_ENDPOINT, user, schema_v3(label, build_schema))
        log_prompt(outdir, provider, model, "v3-endpoint", SYSTEM_PROMPT_V3_ENDPOINT, user, raw, st,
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
    raw, st = caller(model, SYSTEM_PROMPT_V3_SYNTHESE, user, schema_synthese(labels, build_schema))
    log_prompt(outdir, provider, model, "v3-synthese", SYSTEM_PROMPT_V3_SYNTHESE, user, raw, st,
               round(time.time() - t, 1), f"{suffix}_synthese")
    s = json.loads(raw)
    for k in totals:
        totals[k] += st.get(k) or 0
    report = {"resume_executif": s["resume_executif"], "conclusions": conclusions,
              "goulots_principaux": s["goulots_principaux"],
              "recommandations": s["recommandations"], "limites": s["limites"]}
    return json.dumps(report, ensure_ascii=False), totals
