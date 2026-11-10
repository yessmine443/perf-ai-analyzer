"""Étape 6 : rédaction du rapport synthétique par un modèle de langage (Ollama par défaut, Gemini en option)."""
import argparse
import json
import os
import re
import time
from datetime import datetime
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent

PROMPT_VERSION = "v1"  # à incrémenter à chaque modification du prompt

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


def load_env(path: Path = ROOT / ".env") -> None:
    if path.exists():
        for line in path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def build_digest(comp: dict, b1: dict, b2: dict) -> dict:
    """Résumé compact des résultats : uniquement ce dont l'IA a besoin."""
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
        "contexte": {
            "application": "API e-commerce (boutique Orebi) testée en version v1 puis v2",
            "charge": "30 utilisateurs virtuels pendant 180 s, plus 2 administrateurs ; 30 s de montée en charge exclues",
            "objectif_sla": f"p95 <= {b1['regles']['sla_p95_ms']} ms",
            "unites": "temps en millisecondes, variations en pourcentage, taux d'erreurs en pourcentage",
        },
        "lecture_des_champs": {
            "ic95_delta_*_pct": "intervalle de confiance à 95 % de la variation ; fiable s'il ne contient pas de valeurs proches de 0",
            "mannwhitney_p / fisher_p": "probabilité que l'écart soit dû au hasard ; < 0,01 = fiable",
            "cliff_delta": "taille d'effet de -1 à 1 ; positif = v2 plus lente",
            "CONTENTION": "l'endpoint ralentit quand un autre endpoint est en cours d'exécution",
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


def render_markdown(report: dict, digest: dict, meta: dict) -> str:
    lines = [
        "# Rapport d'analyse de performance v1 → v2",
        "",
        f"> **Généré par IA** ({meta['fournisseur']} / `{meta['modele']}`) le {meta['date']}.",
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
        stat = digest["endpoints"].get(c["endpoint"], {}).get("verdict_statistique", "?")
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


def log_prompt(outdir: Path, provider: str, model: str, user_prompt: str,
               raw: str, stats: dict, duration: float, suffix: str) -> None:
    """Journal de prompts : chaque appel à l'IA est enregistré (prompts complets, réglages, sortie)."""
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    pdir = outdir / "prompts"
    pdir.mkdir(parents=True, exist_ok=True)
    base = f"{stamp}_{PROMPT_VERSION}_{re.sub(r'[^A-Za-z0-9.-]+', '_', model)}{suffix}"
    files = {"systeme": f"prompts/{base}_systeme.txt",
             "utilisateur": f"prompts/{base}_utilisateur.txt",
             "sortie": f"prompts/{base}_sortie.txt"}
    (outdir / files["systeme"]).write_text(SYSTEM_PROMPT)
    (outdir / files["utilisateur"]).write_text(user_prompt)
    (outdir / files["sortie"]).write_text(raw)
    entry = {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "version_prompt": PROMPT_VERSION,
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


def main():
    load_env()
    parser = argparse.ArgumentParser(description="Rapport de performance rédigé par IA")
    parser.add_argument("--provider", default=os.getenv("LLM_PROVIDER", "ollama"),
                        choices=["ollama", "gemini"])
    parser.add_argument("--model", help="Nom du modèle (par défaut : OLLAMA_MODEL ou GEMINI_MODEL)")
    parser.add_argument("--comparison", default="results/comparison.json")
    parser.add_argument("--bottlenecks-v1", default="results/v1/bottlenecks.json")
    parser.add_argument("--bottlenecks-v2", default="results/v2/bottlenecks.json")
    parser.add_argument("--outdir", default="reports")
    parser.add_argument("--suffix", default="", help="Suffixe des fichiers produits, ex. _run2 (évite d'écraser un rapport)")
    args = parser.parse_args()

    model = args.model or (os.getenv("OLLAMA_MODEL", "qwen2.5:3b") if args.provider == "ollama"
                           else os.getenv("GEMINI_MODEL", "gemini-3.8-flash"))

    comp = json.loads(Path(args.comparison).read_text())
    b1 = json.loads(Path(args.bottlenecks_v1).read_text())
    b2 = json.loads(Path(args.bottlenecks_v2).read_text())

    digest = build_digest(comp, b1, b2)
    labels = sorted(digest["endpoints"].keys())
    schema = build_schema(labels)
    user_prompt = ("Voici les résultats calculés des tests de performance :\n\n```json\n"
                   + json.dumps(digest, indent=1, ensure_ascii=False)
                   + "\n```\n\nRédige le rapport : une conclusion par endpoint (les "
                   + str(len(labels)) + "), les goulots principaux, des recommandations concrètes et les limites.")

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / "digest.json").write_text(json.dumps(digest, indent=2, ensure_ascii=False))

    print(f"Envoi à {args.provider} / {model} (peut prendre 2 à 4 minutes sur la VM)...")
    t0 = time.time()
    caller = call_ollama if args.provider == "ollama" else call_gemini
    raw, stats = caller(model, SYSTEM_PROMPT, user_prompt, schema)
    duration = round(time.time() - t0, 1)
    log_prompt(outdir, args.provider, model, user_prompt, raw, stats, duration, args.suffix)

    slug = re.sub(r"[^A-Za-z0-9.-]+", "_", f"{args.provider}_{model}") + args.suffix
    try:
        report = json.loads(raw)
    except json.JSONDecodeError:
        bad = outdir / f"rapport_ia_{slug}_BRUT.txt"
        bad.write_text(raw)
        raise SystemExit(f"Réponse non JSON, enregistrée dans {bad}")

    meta = {"fournisseur": args.provider, "modele": model,
            "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "duree_s": duration, "stats": stats}
    (outdir / f"rapport_ia_{slug}.json").write_text(
        json.dumps({"meta": meta, "rapport": report}, indent=2, ensure_ascii=False))
    md = render_markdown(report, digest, meta)
    (outdir / f"rapport_ia_{slug}.md").write_text(md)

    print(f"Terminé en {duration} s | tokens entrée {stats.get('tokens_entree')} | "
          f"sortie {stats.get('tokens_sortie')}")
    print(f"Rapport : {outdir / f'rapport_ia_{slug}.md'}\n")
    print(f"{'Endpoint':20} {'IA':22} {'Statistique':22} Cause")
    for c in report["conclusions"]:
        stat = digest["endpoints"][c["endpoint"]]["verdict_statistique"]
        print(f"{c['endpoint']:20} {c['classification']:22} {stat:22} {c['cause_racine']}")


if __name__ == "__main__":
    main()
