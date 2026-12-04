"""Étape 6 : rédaction du rapport synthétique par un modèle de langage (Ollama par défaut, Gemini en option).

Deux modes :
  complet  : l'IA reçoit les mesures ET les verdicts statistiques (prompt v1)
  ia-seule : l'IA reçoit uniquement les mesures, sans verdict ni test statistique
"""
import argparse
import json
import os
import re
import time
from datetime import datetime
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent

CLASSES = ["REGRESSION", "REGRESSION_PROBABLE", "REGRESSION_INDUITE",
           "AMELIORATION", "AMELIORATION_PROBABLE", "STABLE", "NON_CONCLUANT"]

SYSTEM_PROMPT = """Tu es un ingénieur performance senior. Tu rédiges en français un rapport d'analyse à partir de résultats de tests de charge DÉJÀ CALCULÉS.

Règles strictes :
1. Utilise UNIQUEMENT les chiffres présents dans les données fournies. N'invente aucun chiffre et ne fais aucun nouveau calcul.
2. Chaque conclusion cite l'endpoint concerné et au moins un chiffre qui la justifie, recopié exactement tel qu'il apparaît dans les données.
3. Définitions à respecter :
   - REGRESSION : l'endpoint est devenu plus lent ou produit plus d'erreurs en v2, à cause de son propre changement.
   - REGRESSION_PROBABLE : même chose, mais la preuve statistique est faible (verdict statistique "PROBABLE").
   - REGRESSION_INDUITE : l'endpoint ralentit en v2, mais les constats de CONTENTION indiquent qu'un autre endpoint en est la cause probable.
   - AMELIORATION / AMELIORATION_PROBABLE : l'endpoint est devenu plus rapide ou plus fiable.
   - STABLE : pas d'écart significatif.
   - NON_CONCLUANT : un écart est visible mais il n'est pas fiable statistiquement.
   - GOULOT (champ est_goulot) : endpoint qui limite les performances (SLA dépassé, part dominante du temps, pics), qu'il ait régressé ou non. Un goulot n'est PAS forcément une régression.
4. Le champ "verdict_statistique" provient de tests statistiques. Tu peux l'affiner si les constats le justifient, mais tu dois expliquer tout désaccord dans la justification.
5. Exprime l'incertitude : un verdict "PROBABLE" ou "NON_CONCLUANT" ne doit jamais être présenté comme une certitude.
6. Le champ cause_racine contient le nom de l'endpoint responsable, ou "propre code" si l'endpoint est responsable de son propre changement, ou "aucune" s'il n'y a pas de problème, ou "inconnue".
7. Réponds uniquement avec un objet JSON conforme au schéma demandé."""

SYSTEM_PROMPT_IA_SEULE = """Tu es un ingénieur performance senior. Tu analyses en français les mesures brutes de tests de charge sur deux versions (v1 et v2) d'une application, puis tu rédiges un rapport.

Aucun verdict ni test statistique ne t'est fourni : c'est à toi de décider, à partir des mesures, si chaque endpoint a régressé, s'est amélioré ou est resté stable.

Règles strictes :
1. Utilise UNIQUEMENT les chiffres présents dans les données fournies. N'invente aucun chiffre. Tu peux comparer des valeurs, mais tu ne cites que des chiffres présents dans les données.
2. Chaque conclusion cite l'endpoint concerné et au moins un chiffre qui la justifie, recopié exactement tel qu'il apparaît dans les données.
3. Définitions à respecter :
   - REGRESSION : l'endpoint est devenu plus lent ou produit plus d'erreurs en v2, à cause de son propre changement.
   - REGRESSION_PROBABLE : même chose, mais la preuve est faible (écart limité ou peu de mesures).
   - REGRESSION_INDUITE : l'endpoint ralentit en v2, mais les données de contention indiquent qu'un autre endpoint en est la cause probable.
   - AMELIORATION / AMELIORATION_PROBABLE : l'endpoint est devenu plus rapide ou plus fiable.
   - STABLE : pas d'écart significatif.
   - NON_CONCLUANT : un écart est visible mais il n'est pas fiable.
   - GOULOT (champ est_goulot) : endpoint qui limite les performances (SLA dépassé, part dominante du temps, pics), qu'il ait régressé ou non. Un goulot n'est PAS forcément une régression.
4. Tiens compte de la fiabilité : un écart faible, mesuré sur peu de requêtes (champ samples), ou visible seulement sur un percentile élevé d'un endpoint très variable (beaucoup de pics) peut être dû au hasard. Dans ce cas, choisis NON_CONCLUANT, STABLE ou une classification PROBABLE.
5. Exprime l'incertitude dans la justification et dans le champ confiance.
6. Le champ cause_racine contient le nom de l'endpoint responsable, ou "propre code" si l'endpoint est responsable de son propre changement, ou "aucune" s'il n'y a pas de problème, ou "inconnue".
7. Réponds uniquement avec un objet JSON conforme au schéma demandé."""

DEFS = """   - REGRESSION : l'endpoint est devenu plus lent ou produit plus d'erreurs en v2, à cause de son propre changement.
   - REGRESSION_PROBABLE : même chose, mais la preuve statistique est faible (verdict statistique "PROBABLE").
   - REGRESSION_INDUITE : l'endpoint ralentit en v2, mais les constats de CONTENTION indiquent qu'un autre endpoint en est la cause probable.
   - AMELIORATION / AMELIORATION_PROBABLE : l'endpoint est devenu plus rapide ou plus fiable.
   - STABLE : pas d'écart significatif.
   - NON_CONCLUANT : un écart est visible mais il n'est pas fiable statistiquement."""

SYSTEM_PROMPT_V2_ENDPOINT = """Tu es un ingénieur performance senior. Tu analyses en français UN SEUL endpoint d'une API, à partir de résultats de tests de charge DÉJÀ CALCULÉS (version v1 puis version v2).

Règles strictes :
1. Utilise UNIQUEMENT les chiffres présents dans les données fournies. N'invente aucun chiffre et ne fais aucun nouveau calcul.
2. Cite au moins un chiffre qui justifie ta conclusion, recopié exactement tel qu'il apparaît dans les données.
3. Définitions à respecter :
   - REGRESSION : l'endpoint est devenu plus lent ou produit plus d'erreurs en v2, à cause de son propre changement.
   - REGRESSION_PROBABLE : même chose, mais la preuve statistique est faible (verdict statistique "PROBABLE").
   - REGRESSION_INDUITE : l'endpoint ralentit en v2, mais les constats de CONTENTION indiquent qu'un autre endpoint en est la cause probable.
   - AMELIORATION / AMELIORATION_PROBABLE : l'endpoint est devenu plus rapide ou plus fiable.
   - STABLE : pas d'écart significatif.
   - NON_CONCLUANT : un écart est visible mais il n'est pas fiable statistiquement.
4. Le champ "verdict_statistique" provient de tests statistiques. Tu peux l'affiner si les constats le justifient, mais tu dois expliquer tout désaccord dans la justification.
5. Exprime l'incertitude : un verdict "PROBABLE" ou "NON_CONCLUANT" ne doit jamais être présenté comme une certitude.
6. Cause racine, à déduire des données de CET endpoint :
   - si l'endpoint a ralenti en v2 ET que ses constats v2 contiennent une CONTENTION avec un endpoint dont le verdict statistique est une régression, la cause est le nom de cet endpoint (classification REGRESSION_INDUITE) ;
   - sinon, si l'endpoint a régressé ou s'est amélioré, la cause est "propre code" ;
   - s'il n'y a ni régression ni amélioration démontrée, la cause est "aucune".
7. est_goulot vaut true seulement si les constats de l'endpoint contiennent SLA_DEPASSE ou TEMPS_DOMINANT.
8. Ne parle que de cet endpoint. Réponds uniquement avec un objet JSON conforme au schéma demandé."""

SYSTEM_PROMPT_V2_SYNTHESE = """Tu es un ingénieur performance senior. À partir des conclusions par endpoint déjà établies et des profils de la version v2, tu rédiges en français la synthèse d'un rapport de performance.

Règles strictes :
1. Utilise UNIQUEMENT les chiffres présents dans les données fournies. N'invente aucun chiffre.
2. resume_executif : 3 à 5 phrases cohérentes avec les conclusions par endpoint ; mentionne les régressions, les améliorations et s'il faut livrer ou non la v2.
3. goulots_principaux : uniquement les endpoints dont est_goulot vaut true dans les conclusions, avec le chiffre qui le justifie.
4. recommandations : des actions concrètes et vérifiables (quoi changer, sur quel endpoint), jamais des intentions générales comme « améliorer les performances ».
5. limites : les incertitudes réelles (verdicts PROBABLE ou NON_CONCLUANT, taille des échantillons).
6. Réponds uniquement avec un objet JSON conforme au schéma demandé."""

# mode -> (version du prompt, prompt système)
PROMPTS = {"complet": ("v1", SYSTEM_PROMPT),
           "ia-seule": ("ia-seule-v1", SYSTEM_PROMPT_IA_SEULE),
           "v2": ("v2", SYSTEM_PROMPT_V2_ENDPOINT),
           "v3": ("v3", "voir analyzer/prompt_v3.py"),
           "v4": ("v4", "voir analyzer/prompt_v4.py")}


def load_env(path: Path = ROOT / ".env") -> None:
    if path.exists():
        for line in path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def context(b1: dict) -> dict:
    return {
        "application": "API e-commerce (boutique Orebi) testée en version v1 puis v2",
        "charge": "30 utilisateurs virtuels pendant 180 s, plus 2 administrateurs ; 30 s de montée en charge exclues",
        "objectif_sla": f"p95 <= {b1['regles']['sla_p95_ms']} ms",
        "unites": "temps en millisecondes, variations en pourcentage, taux d'erreurs en pourcentage",
    }


def build_digest(comp: dict, b1: dict, b2: dict) -> dict:
    """Mode complet : mesures + verdicts et tests statistiques + constats interprétés."""
    lat_keys = ["p50_v1", "p50_v2", "delta_p50_pct", "ic95_delta_p50_pct",
                "p90_v1", "p90_v2", "delta_p90_pct", "ic95_delta_p90_pct",
                "mannwhitney_p", "cliff_delta", "verdict"]
    err_keys = ["errors_v1", "errors_v2", "rate_v1_pct", "rate_v2_pct", "fisher_p", "verdict"]
    prof_keys = ["p95_ms", "time_share_pct", "spike_rate_pct", "error_rate_pct"]

    endpoints = {}
    for label, e in comp["endpoints"].items():
        lat, err = e.get("latence", {}), e.get("erreurs", {})
        endpoints[label] = {
            "verdict_statistique": e["verdict"],
            "latence_v1_vers_v2": {k: lat.get(k) for k in lat_keys},
            "erreurs_v1_vers_v2": {k: err.get(k) for k in err_keys},
            "profil_v1": {k: b1["profil"][label][k] for k in prof_keys},
            "profil_v2": {k: b2["profil"][label][k] for k in prof_keys},
            "constats_v1": [f"[{f['type']}] {f['detail']}" for f in b1["constats"].get(label, [])],
            "constats_v2": [f"[{f['type']}] {f['detail']}" for f in b2["constats"].get(label, [])],
        }

    return {
        "contexte": context(b1),
        "lecture_des_champs": {
            "ic95_delta_*_pct": "intervalle de confiance à 95 % de la variation ; fiable s'il ne contient pas de valeurs proches de 0",
            "mannwhitney_p / fisher_p": "probabilité que l'écart soit dû au hasard ; < 0,01 = fiable",
            "cliff_delta": "taille d'effet de -1 à 1 ; positif = v2 plus lente",
            "CONTENTION": "l'endpoint ralentit quand un autre endpoint est en cours d'exécution",
        },
        "endpoints": endpoints,
    }


def build_digest_raw(comp: dict, b1: dict, b2: dict) -> dict:
    """Mode ia-seule : mesures uniquement, sans verdict, test statistique ni constat interprété."""

    def contention(b: dict, label: str) -> list:
        return [{"cause": c["cause"], "exposition_pct": c["exposition_pct"],
                 "mediane_sans_ms": c["mediane_sans_ms"], "mediane_avec_ms": c["mediane_avec_ms"],
                 "ratio": c["ratio"]}
                for c in b["contention"] if c["victime"] == label]

    endpoints = {}
    for label, e in comp["endpoints"].items():
        lat, err = e.get("latence", {}), e.get("erreurs", {})
        p1, p2 = b1["profil"][label], b2["profil"][label]
        endpoints[label] = {
            "latence_ms": {
                "p50_v1": lat.get("p50_v1"), "p50_v2": lat.get("p50_v2"),
                "p90_v1": lat.get("p90_v1"), "p90_v2": lat.get("p90_v2"),
                "p95_v1": p1["p95_ms"], "p95_v2": p2["p95_ms"],
                "p99_v1": p1["p99_ms"], "p99_v2": p2["p99_ms"],
            },
            "erreurs_v1_vers_v2": {
                "samples_v1": e.get("samples_v1"), "samples_v2": e.get("samples_v2"),
                "errors_v1": err.get("errors_v1"), "errors_v2": err.get("errors_v2"),
                "rate_v1_pct": err.get("rate_v1_pct"), "rate_v2_pct": err.get("rate_v2_pct"),
            },
            "profil_v1": {"time_share_pct": p1["time_share_pct"], "spike_rate_pct": p1["spike_rate_pct"]},
            "profil_v2": {"time_share_pct": p2["time_share_pct"], "spike_rate_pct": p2["spike_rate_pct"]},
            "contention_v1": contention(b1, label),
            "contention_v2": contention(b2, label),
        }

    return {
        "contexte": context(b1),
        "lecture_des_champs": {
            "samples_v1 / samples_v2": "nombre de requêtes mesurées pour chaque version",
            "time_share_pct": "part de l'endpoint dans le temps de réponse cumulé de tous les utilisateurs",
            "spike_rate_pct": "pourcentage de requêtes plus lentes que 3 fois la médiane",
            "contention_v1 / contention_v2": "pour chaque autre endpoint (cause) : pourcentage des requêtes démarrées pendant qu'il était en cours (exposition_pct), médiane sans et avec lui, et rapport des deux (ratio)",
        },
        "endpoints": endpoints,
    }


def build_schema(labels: list[str]) -> dict:
    return {
        "type": "object",
        "properties": {
            "resume_executif": {"type": "string"},
            "conclusions": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "endpoint": {"type": "string", "enum": labels},
                        "classification": {"type": "string", "enum": CLASSES},
                        "est_goulot": {"type": "boolean"},
                        "cause_racine": {"type": "string"},
                        "justification": {"type": "string"},
                        "chiffres_cites": {"type": "array", "items": {"type": "string"}},
                        "confiance": {"type": "string", "enum": ["haute", "moyenne", "faible"]},
                    },
                    "required": ["endpoint", "classification", "est_goulot", "cause_racine",
                                 "justification", "chiffres_cites", "confiance"],
                },
            },
            "goulots_principaux": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {"endpoint": {"type": "string", "enum": labels},
                                   "explication": {"type": "string"}},
                    "required": ["endpoint", "explication"],
                },
            },
            "recommandations": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {"action": {"type": "string"},
                                   "priorite": {"type": "string", "enum": ["haute", "moyenne", "basse"]},
                                   "endpoint": {"type": "string"}},
                    "required": ["action", "priorite", "endpoint"],
                },
            },
            "limites": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["resume_executif", "conclusions", "goulots_principaux",
                     "recommandations", "limites"],
    }


def call_ollama(model: str, system: str, user: str, schema: dict) -> tuple[str, dict]:
    url = os.getenv("OLLAMA_URL", "http://localhost:11434") + "/api/chat"
    payload = {
        "model": model,
        "stream": False,
        "format": schema,
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": user}],
        "options": {
            "num_gpu": 0,            # force le CPU (la carte graphique virtuelle de la VM est très lente)
            "num_thread": int(os.getenv("OLLAMA_THREADS", os.cpu_count() or 4)),
            "num_ctx": 8192,
            "temperature": 0.2,
            "seed": 42,
        },
    }
    r = requests.post(url, json=payload, timeout=1800)
    r.raise_for_status()
    data = r.json()
    stats = {
        "tokens_entree": data.get("prompt_eval_count"),
        "tokens_sortie": data.get("eval_count"),
        "duree_modele_s": round(data.get("total_duration", 0) / 1e9, 1),
    }
    return data["message"]["content"], stats


def call_gemini(model: str, system: str, user: str, schema: dict) -> tuple[str, dict]:
    """Option : nécessite une clé Gemini avec facturation active (non testée dans ce projet)."""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{
            "text": user + "\n\nSchéma JSON attendu :\n" + json.dumps(schema, ensure_ascii=False)}]}],
        "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"},
    }
    r = requests.post(url, headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
                      json=payload, timeout=300)
    r.raise_for_status()
    data = r.json()
    usage = data.get("usageMetadata", {})
    return (data["candidates"][0]["content"]["parts"][0]["text"],
            {"tokens_entree": usage.get("promptTokenCount"),
             "tokens_sortie": usage.get("candidatesTokenCount")})


def log_prompt(outdir: Path, provider: str, model: str, version: str, system: str,
               user_prompt: str, raw: str, stats: dict, duration: float, suffix: str) -> None:
    """Journal de prompts : chaque appel à l'IA est enregistré (prompts complets, réglages, sortie)."""
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    pdir = outdir / "prompts"
    pdir.mkdir(parents=True, exist_ok=True)
    base = f"{stamp}_{version}_{re.sub(r'[^A-Za-z0-9.-]+', '_', model)}{suffix}"
    files = {"systeme": f"prompts/{base}_systeme.txt",
             "utilisateur": f"prompts/{base}_utilisateur.txt",
             "sortie": f"prompts/{base}_sortie.txt"}
    (outdir / files["systeme"]).write_text(system)
    (outdir / files["utilisateur"]).write_text(user_prompt)
    (outdir / files["sortie"]).write_text(raw)
    entry = {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "version_prompt": version,
        "fournisseur": provider,
        "modele": model,
        "reglages": ({"temperature": 0.2, "seed": 42, "num_ctx": 8192, "num_gpu": 0,
                      "format": "schéma JSON imposé"} if provider == "ollama"
                     else {"temperature": 0.2, "format": "JSON (schéma dans le prompt)"}),
        "fichiers": files,
        "duree_s": duration,
        **stats,
    }
    with open(outdir / "journal_prompts.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def schema_conclusion(label: str) -> dict:
    return build_schema([label])["properties"]["conclusions"]["items"]


def schema_synthese(labels: list[str]) -> dict:
    full = build_schema(labels)
    return {"type": "object",
            "properties": {k: v for k, v in full["properties"].items() if k != "conclusions"},
            "required": [k for k in full["required"] if k != "conclusions"]}


def run_v2(caller, model: str, digest: dict, stat_verdicts: dict, outdir: Path,
           provider: str, suffix: str) -> tuple[str, dict]:
    """Prompt v2 : un appel par endpoint (contexte court), puis un appel de synthèse."""
    labels = sorted(digest["endpoints"])
    conclusions = []
    totals = {"tokens_entree": 0, "tokens_sortie": 0}
    for label in labels:
        data = {"contexte": digest["contexte"], "lecture_des_champs": digest["lecture_des_champs"],
                "endpoint": label, "donnees": digest["endpoints"][label],
                "verdicts_statistiques_des_autres_endpoints":
                    {k: v for k, v in stat_verdicts.items() if k != label}}
        user = ("Analyse uniquement l'endpoint " + label + " à partir de ces résultats calculés :\n\n```json\n"
                + json.dumps(data, indent=1, ensure_ascii=False) + "\n```")
        t = time.time()
        raw, st = caller(model, SYSTEM_PROMPT_V2_ENDPOINT, user, schema_conclusion(label))
        log_prompt(outdir, provider, model, "v2-endpoint", SYSTEM_PROMPT_V2_ENDPOINT, user, raw, st,
                   round(time.time() - t, 1), f"{suffix}_{label}")
        c = json.loads(raw)
        c["endpoint"] = label
        conclusions.append(c)
        for k in totals:
            totals[k] += st.get(k) or 0
        print(f"  {label:20} {c['classification']:22} cause : {c['cause_racine']}")

    synth = {"contexte": digest["contexte"], "conclusions": conclusions,
             "profils_v2": {l: digest["endpoints"][l]["profil_v2"] for l in labels},
             "constats_v2": {l: digest["endpoints"][l]["constats_v2"] for l in labels}}
    user = ("Voici les conclusions par endpoint et les profils de la version v2 :\n\n```json\n"
            + json.dumps(synth, indent=1, ensure_ascii=False) + "\n```\n\nRédige la synthèse.")
    t = time.time()
    raw, st = caller(model, SYSTEM_PROMPT_V2_SYNTHESE, user, schema_synthese(labels))
    log_prompt(outdir, provider, model, "v2-synthese", SYSTEM_PROMPT_V2_SYNTHESE, user, raw, st,
               round(time.time() - t, 1), f"{suffix}_synthese")
    s = json.loads(raw)
    for k in totals:
        totals[k] += st.get(k) or 0
    report = {"resume_executif": s["resume_executif"], "conclusions": conclusions,
              "goulots_principaux": s["goulots_principaux"],
              "recommandations": s["recommandations"], "limites": s["limites"]}
    return json.dumps(report, ensure_ascii=False), totals


def render_markdown(report: dict, stat_verdicts: dict, meta: dict) -> str:
    lines = [
        "# Rapport d'analyse de performance v1 → v2",
        "",
        f"> **Généré par IA** ({meta['fournisseur']} / `{meta['modele']}`, mode `{meta['mode']}`, "
        f"prompt `{meta['version_prompt']}`) le {meta['date']}.",
        "> **Statut : À VALIDER par les étudiants.** Les conclusions ci-dessous ne sont pas vérifiées.",
        "",
        "## Résumé",
        "",
        report["resume_executif"],
        "",
        "## Conclusions par endpoint",
        "",
        "| Endpoint | Classification IA | Verdict statistique | Goulot | Cause racine | Confiance |",
        "|---|---|---|---|---|---|",
    ]
    for c in report["conclusions"]:
        stat = stat_verdicts.get(c["endpoint"], "?")
        flag = "" if c["classification"] == stat else " ⚠️"
        lines.append(f"| {c['endpoint']} | {c['classification']}{flag} | {stat} | "
                     f"{'oui' if c['est_goulot'] else 'non'} | {c['cause_racine']} | {c['confiance']} |")
    lines += ["", "⚠️ = l'IA s'écarte du verdict statistique : désaccord à examiner en priorité.", ""]

    for c in report["conclusions"]:
        lines += [f"### {c['endpoint']}", "", c["justification"], "",
                  "Chiffres cités : " + ", ".join(f"`{x}`" for x in c["chiffres_cites"]), ""]

    lines += ["## Goulots d'étranglement principaux", ""]
    lines += [f"- **{g['endpoint']}** : {g['explication']}" for g in report["goulots_principaux"]]
    lines += ["", "## Recommandations", ""]
    lines += [f"- [{r['priorite']}] **{r['endpoint']}** : {r['action']}" for r in report["recommandations"]]
    lines += ["", "## Limites de l'analyse", ""]
    lines += [f"- {x}" for x in report["limites"]]
    lines += ["", "---", "",
              f"Tokens en entrée : {meta['stats'].get('tokens_entree')} | "
              f"tokens en sortie : {meta['stats'].get('tokens_sortie')} | "
              f"durée totale : {meta['duree_s']} s"]
    return "\n".join(lines)


def main():
    load_env()
    parser = argparse.ArgumentParser(description="Rapport de performance rédigé par IA")
    parser.add_argument("--provider", default=os.getenv("LLM_PROVIDER", "ollama"),
                        choices=["ollama", "gemini"])
    parser.add_argument("--model", help="Nom du modèle (par défaut : OLLAMA_MODEL ou GEMINI_MODEL)")
    parser.add_argument("--mode", default="complet", choices=list(PROMPTS),
                        help="complet : mesures + verdicts statistiques ; ia-seule : mesures uniquement")
    parser.add_argument("--comparison", default="results/comparison.json")
    parser.add_argument("--bottlenecks-v1", default="results/v1/bottlenecks.json")
    parser.add_argument("--bottlenecks-v2", default="results/v2/bottlenecks.json")
    parser.add_argument("--outdir", default="reports")
    parser.add_argument("--suffix", default="", help="Suffixe des fichiers produits, ex. _run2 (évite d'écraser un rapport)")
    args = parser.parse_args()

    model = args.model or (os.getenv("OLLAMA_MODEL", "qwen2.5:3b") if args.provider == "ollama"
                           else os.getenv("GEMINI_MODEL", "gemini-3.8-flash"))
    version, system_prompt = PROMPTS[args.mode]
    mode_tag = "" if args.mode == "complet" else f"_{args.mode}"

    comp = json.loads(Path(args.comparison).read_text())
    b1 = json.loads(Path(args.bottlenecks_v1).read_text())
    b2 = json.loads(Path(args.bottlenecks_v2).read_text())
    stat_verdicts = {k: e["verdict"] for k, e in comp["endpoints"].items()}

    digest = build_digest_raw(comp, b1, b2) if args.mode == "ia-seule" else build_digest(comp, b1, b2)
    labels = sorted(digest["endpoints"].keys())
    schema = build_schema(labels)
    intro = ("Voici les résultats calculés des tests de performance :" if args.mode == "complet"
             else "Voici les mesures brutes des tests de performance (aucun verdict n'est fourni) :")
    user_prompt = (intro + "\n\n```json\n"
                   + json.dumps(digest, indent=1, ensure_ascii=False)
                   + "\n```\n\nRédige le rapport : une conclusion par endpoint (les "
                   + str(len(labels)) + "), les goulots principaux, des recommandations concrètes et les limites.")

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / f"digest{mode_tag}.json").write_text(json.dumps(digest, indent=2, ensure_ascii=False))

    print(f"Envoi à {args.provider} / {model}, mode {args.mode}, prompt {version} "
          "(peut prendre 2 à 5 minutes sur la VM)...")
    t0 = time.time()
    caller = call_ollama if args.provider == "ollama" else call_gemini
    if args.mode == "v4":
        try:
            from analyzer.prompt_v4 import run_v4
        except ImportError:
            from prompt_v4 import run_v4
        raw, stats = run_v4(caller, model, digest, stat_verdicts, b1, b2, outdir, args.provider,
                            mode_tag + args.suffix, build_schema, log_prompt)
        duration = round(time.time() - t0, 1)
    elif args.mode == "v3":
        try:
            from analyzer.prompt_v3 import run_v3
        except ImportError:
            from prompt_v3 import run_v3
        raw, stats = run_v3(caller, model, digest, stat_verdicts, b1, b2, outdir, args.provider,
                            mode_tag + args.suffix, build_schema, log_prompt)
        duration = round(time.time() - t0, 1)
    elif args.mode == "v2":
        raw, stats = run_v2(caller, model, digest, stat_verdicts, outdir, args.provider,
                            mode_tag + args.suffix)
        duration = round(time.time() - t0, 1)
    else:
        raw, stats = caller(model, system_prompt, user_prompt, schema)
        duration = round(time.time() - t0, 1)
        log_prompt(outdir, args.provider, model, version, system_prompt, user_prompt,
                   raw, stats, duration, mode_tag + args.suffix)

    slug = re.sub(r"[^A-Za-z0-9.-]+", "_", f"{args.provider}_{model}") + mode_tag + args.suffix
    try:
        report = json.loads(raw)
    except json.JSONDecodeError:
        bad = outdir / f"rapport_ia_{slug}_BRUT.txt"
        bad.write_text(raw)
        raise SystemExit(f"Réponse non JSON, enregistrée dans {bad}")

    meta = {"fournisseur": args.provider, "modele": model, "mode": args.mode,
            "version_prompt": version,
            "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "duree_s": duration, "stats": stats}
    (outdir / f"rapport_ia_{slug}.json").write_text(
        json.dumps({"meta": meta, "rapport": report}, indent=2, ensure_ascii=False))
    (outdir / f"rapport_ia_{slug}.md").write_text(render_markdown(report, stat_verdicts, meta))

    print(f"Terminé en {duration} s | tokens entrée {stats.get('tokens_entree')} | "
          f"sortie {stats.get('tokens_sortie')}")
    print(f"Rapport : {outdir / f'rapport_ia_{slug}.md'}\n")
    print(f"{'Endpoint':20} {'IA':22} {'Statistique':22} Cause")
    for c in report["conclusions"]:
        print(f"{c['endpoint']:20} {c['classification']:22} "
              f"{stat_verdicts.get(c['endpoint'], '?'):22} {c['cause_racine']}")


if __name__ == "__main__":
    main()
