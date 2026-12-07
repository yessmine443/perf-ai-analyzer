"""Interface de démonstration de perf-ai-analyzer.

Lancement (depuis la racine du projet) : python -m uvicorn demo.server:app --port 8500
Le serveur n'exécute qu'une liste fixe de commandes, une seule à la fois.
"""
import json
import os
import socket
import subprocess
import threading
import time
import uuid
from pathlib import Path
from urllib.parse import quote

import requests
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, PlainTextResponse

ROOT = Path(__file__).resolve().parent.parent
(ROOT / "demo-out").mkdir(exist_ok=True)
JMETER_BIN = Path.home() / "apache-jmeter-5.6.3" / "bin"
CA_BUNDLE = Path.home() / ".kiwi" / "ca-bundle.pem"
SUT = {"v1": 8001, "v2": 8002}

app = FastAPI(title="Démo perf-ai-analyzer")


def run_env() -> dict:
    env = dict(os.environ)
    if env.get("JRE_HOME") and not Path(env["JRE_HOME"], "bin", "java").exists():
        env.pop("JRE_HOME")                                   # JRE_HOME cassé (Eclipse)
    env["PATH"] = f"{ROOT / '.venv' / 'bin'}:{JMETER_BIN}:{env.get('PATH', '')}"
    env["PYTHONUNBUFFERED"] = "1"                             # sortie en direct dans la console
    if CA_BUNDLE.exists():
        env["SSL_CERT_FILE"] = env["REQUESTS_CA_BUNDLE"] = str(CA_BUNDLE)
    return env


# ------------------------------------------------------------------ actions autorisées
COURT = "USERS=10 RAMPUP=10 DURATION=60 WARMUP=10"
BUILD = "\"Démo $(date '+%Y-%m-%d %H:%M')\""
ACTIONS = {
    "tests": ("Tests unitaires et fonctionnels (pytest)",
              ["python -m pytest -m 'not perf' -v -p no:cacheprovider"]),
    "portail": ("Portail de performance (pytest, un cas par endpoint)",
                ["for f in demo-out/ci/comparison.json demo-out/analyse/comparison.json results/comparison.json; "
                 "do [ -f \"$f\" ] && break; done; echo \"Fichier évalué : $f\"; "
                 "PERF_COMPARISON=\"$f\" python -m pytest -m perf -v -p no:cacheprovider"]),
    "analyse": ("Analyse rejouée sur les tirs de référence",
                ["mkdir -p demo-out/analyse",
                 "python analyzer/regression.py results/v1/v1.jtl results/v2/v2.jtl --warmup 30 "
                 "--out demo-out/analyse/comparison.json",
                 "python analyzer/bottlenecks.py results/v1/v1.jtl --warmup 30 --out demo-out/analyse/bottlenecks_v1.json",
                 "python analyzer/bottlenecks.py results/v2/v2.jtl --warmup 30 --out demo-out/analyse/bottlenecks_v2.json"]),
    "fumee": ("Test de fumée JMeter (5 utilisateurs, 30 s, API v1)",
              ["rm -rf demo-out/fumee && mkdir -p demo-out/fumee",
               "jmeter -n -t jmeter/shop_load_test.jmx -Jport=8001 -Jusers=5 -Jrampup=5 -Jduration=30 "
               "-Jjmeter.save.saveservice.output_format=csv -Jjmeter.save.saveservice.timestamp_format=ms "
               "-l demo-out/fumee/v1.jtl -j demo-out/fumee/jmeter.log",
               "python analyzer/jtl_metrics.py demo-out/fumee/v1.jtl --warmup 0"]),
    "chaine": ("Chaîne complète v1 → v2 (courte : 10 utilisateurs, 60 s)",
               [f"OUT=demo-out/ci {COURT} ./ci/pipeline.sh"]),
    "chaine_aa": ("Test A/A v1 → v1 (court : 10 utilisateurs, 60 s)",
                  [f"BASELINE=v1 CANDIDATE=v1 OUT=demo-out/ci-aa {COURT} ./ci/pipeline.sh"]),
    "ia": ("Rapport IA (prompt v3) et validation automatique",
           ["python analyzer/ai_report.py --mode v3 --suffix _demo",
            "python analyzer/validate_ai.py reports/rapport_ia_ollama_qwen2.5_3b_v3_demo.json "
            "--digest reports/digest_v3.json --out reports/validation_auto_ollama_qwen2.5_3b_v3_demo.json"]),
    "grafana": ("Démarrer Grafana et charger les résultats",
                ["docker compose -f monitoring/docker-compose.yml up -d", "sleep 8",
                 "python analyzer/load_grafana.py"]),
    "kiwi": ("Importer les tests dans Kiwi TCMS",
             ["docker compose -f test-management/docker-compose.yml up -d", "sleep 5",
              "python -m pytest -m 'not perf' -q -p no:cacheprovider --junitxml=demo-out/junit_unitaires.xml",
              f"python analyzer/kiwi_sync.py --junit demo-out/junit_unitaires.xml "
              f"--plan 'Tests unitaires et fonctionnels' --plan-type Unit --priority P3 --build {BUILD}",
              f"if [ -f demo-out/ci/junit_perf.xml ]; then python analyzer/kiwi_sync.py "
              f"--junit demo-out/ci/junit_perf.xml --plan 'Portail de performance v1 → v2' --build {BUILD} "
              f"--validation reports/validation_humaine_ollama_qwen2.5_3b.json; "
              f"else echo 'Pas de junit_perf.xml : lancer d abord la chaîne complète'; fi"]),
}

JOBS: dict = {}
LOCK = threading.Lock()
CURRENT = {"id": None}


def _run(job_id: str, commands: list[str]) -> None:
    job = JOBS[job_id]
    env = run_env()
    for cmd in commands:
        job["log"].append(f"$ {cmd}")
        p = subprocess.Popen(["bash", "-c", cmd], cwd=ROOT, env=env, text=True, bufsize=1,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        for line in p.stdout:
            job["log"].append(line.rstrip("\n"))
        p.wait()
        job["codes"].append(p.returncode)
    job["status"] = "termine"
    job["fin"] = time.time()
    CURRENT["id"] = None


@app.post("/api/run/{action}")
def run(action: str):
    if action not in ACTIONS:
        raise HTTPException(404, "Action inconnue")
    with LOCK:
        cur = CURRENT["id"]
        if cur and JOBS[cur]["status"] == "en_cours":
            raise HTTPException(409, f"Action déjà en cours : {JOBS[cur]['label']}")
        job_id = uuid.uuid4().hex[:8]
        JOBS[job_id] = {"label": ACTIONS[action][0], "status": "en_cours", "log": [],
                        "codes": [], "debut": time.time(), "fin": None}
        CURRENT["id"] = job_id
    threading.Thread(target=_run, args=(job_id, ACTIONS[action][1]), daemon=True).start()
    return {"id": job_id, "label": ACTIONS[action][0]}


@app.get("/api/jobs/{job_id}")
def job(job_id: str, since: int = 0):
    j = JOBS.get(job_id)
    if not j:
        raise HTTPException(404, "Action inconnue")
    end = j["fin"] or time.time()
    return {"label": j["label"], "status": j["status"], "codes": j["codes"],
            "log": j["log"][since:], "total": len(j["log"]), "duree_s": round(end - j["debut"], 1)}


# ------------------------------------------------------------------ état des services
def port_open(port: int) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.5):
            return True
    except OSError:
        return False


@app.get("/api/status")
def status():
    res = {}
    for v, port in SUT.items():
        try:
            h = requests.get(f"http://localhost:{port}/api/health", timeout=1).json()
            res[f"api_{v}"] = {"ok": h.get("version") == v,
                               "detail": f"version {h.get('version')}, {h.get('products')} produits"}
        except Exception:
            res[f"api_{v}"] = {"ok": False, "detail": f"arrêtée (port {port})"}
    for name, ports in {"ollama": [11434], "grafana": [3001], "kiwi": [8444], "orebi": [3000, 5173]}.items():
        open_port = next((p for p in ports if port_open(p)), None)
        res[name] = {"ok": open_port is not None,
                     "detail": f"port {open_port}" if open_port else f"arrêté (port {ports[0]})"}
    cur = CURRENT["id"]
    res["action_en_cours"] = JOBS[cur]["label"] if cur and JOBS[cur]["status"] == "en_cours" else None
    return res


# ------------------------------------------------------------------ appels au système sous test
SUT_PATHS = {"health": ("GET", "/api/health"), "catalogue": ("GET", "/api/products?page=1&size=12"),
             "fiche": ("GET", "/api/products/1001"), "inconnu": ("GET", "/api/products/99999"),
             "recherche": ("GET", "/api/search?q={q}"), "commande": ("POST", "/api/orders"),
             "rapport": ("GET", "/api/reports/sales")}
ORDER = {"items": [{"productId": 1001, "quantity": 1, "price": "35.00"}], "total": 35, "paymentMethod": "card"}


def call(version: str, key: str, q: str = "bag"):
    method, path = SUT_PATHS[key]
    url = f"http://localhost:{SUT[version]}{path.format(q=quote(q))}"
    t = time.perf_counter()
    r = requests.request(method, url, json=ORDER if method == "POST" else None, timeout=10)
    return r.status_code, (time.perf_counter() - t) * 1000, r


@app.get("/api/sut/{version}/{key}")
def sut(version: str, key: str, q: str = "bag"):
    if version not in SUT or key not in SUT_PATHS:
        raise HTTPException(404, "Version ou endpoint inconnu")
    try:
        code, ms, r = call(version, key, q)
    except requests.RequestException:
        raise HTTPException(503, f"API {version} injoignable (port {SUT[version]})")
    try:
        body = r.json()
    except ValueError:
        body = r.text
    return {"status": code, "ms": round(ms, 1), "body": body}


@app.get("/api/sut-compare/{key}")
def sut_compare(key: str, n: int = 30):
    if key not in SUT_PATHS:
        raise HTTPException(404, "Endpoint inconnu")
    n = max(1, min(n, 300))
    res = {}
    for v in SUT:                                   # l'une après l'autre, jamais en même temps
        times, errors = [], 0
        for _ in range(n):
            try:
                code, ms, _ = call(v, key)
            except requests.RequestException:
                raise HTTPException(503, f"API {v} injoignable (port {SUT[v]})")
            times.append(ms)
            errors += code >= 500
        times.sort()
        res[v] = {"n": n, "moyenne_ms": round(sum(times) / n, 1), "mediane_ms": round(times[n // 2], 1),
                  "p90_ms": round(times[min(n - 1, int(n * 0.9))], 1),
                  "erreurs": errors, "taux_erreurs_pct": round(100 * errors / n, 1)}
    return res


# ------------------------------------------------------------------ résultats
SOURCES = {
    "reference": ("results/comparison.json", "results/v1/bottlenecks.json", "results/v2/bottlenecks.json"),
    "analyse": ("demo-out/analyse/comparison.json", "demo-out/analyse/bottlenecks_v1.json",
                "demo-out/analyse/bottlenecks_v2.json"),
    "chaine": ("demo-out/ci/comparison.json", "demo-out/ci/baseline/bottlenecks.json",
               "demo-out/ci/candidate/bottlenecks.json"),
    "aa": ("demo-out/ci-aa/comparison.json", "demo-out/ci-aa/baseline/bottlenecks.json",
           "demo-out/ci-aa/candidate/bottlenecks.json"),
}


def load(rel: str):
    p = ROOT / rel
    return json.loads(p.read_text()) if p.exists() else None


@app.get("/api/results/{source}")
def results(source: str):
    if source not in SOURCES:
        raise HTTPException(404, "Source inconnue")
    comp, b1, b2 = (load(r) for r in SOURCES[source])
    return {"disponible": comp is not None, "comparison": comp, "b1": b1, "b2": b2}


@app.get("/api/ia")
def ia():
    versions = {"v1": "", "ia-seule-v1": "_ia-seule", "v2": "_v2", "v3": "_v3", "v4": "_v4"}
    rows = []
    for name, tag in versions.items():
        runs = []
        for suf in ["", "_run2", "_run3"]:
            r = load(f"reports/validation_auto_ollama_qwen2.5_3b{tag}{suf}.json")
            if r:
                runs.append(r["resume"])
        if runs:
            pct = [x["score_pct"] for x in runs]
            rows.append({"version": name, "runs": runs, "moyenne": round(sum(pct) / len(pct), 1)})
    demo = load("reports/validation_auto_ollama_qwen2.5_3b_v3_demo.json")
    journal = {"appels": 0, "minutes": 0.0, "tokens_entree": 0, "tokens_sortie": 0}
    jp = ROOT / "reports" / "journal_prompts.jsonl"
    if jp.exists():
        for line in jp.read_text().splitlines():
            if line.strip():
                c = json.loads(line)
                journal["appels"] += 1
                journal["minutes"] += (c.get("duree_s") or 0) / 60
                journal["tokens_entree"] += c.get("tokens_entree") or 0
                journal["tokens_sortie"] += c.get("tokens_sortie") or 0
    journal["minutes"] = round(journal["minutes"], 1)
    rapports = sorted(str(p.relative_to(ROOT)) for p in (ROOT / "reports").glob("rapport_*.md"))
    return {"versions": rows, "demo": demo["resume"] if demo else None, "journal": journal, "rapports": rapports}


@app.get("/api/validation")
def validation():
    s = load("reports/validation_humaine_ollama_qwen2.5_3b.json")
    if not s:
        return {"disponible": False}
    rows = [{"endpoint": k, "ia_classification": e["ia"]["classification"], "ia_cause": e["ia"]["cause_racine"],
             "classification": e["final"]["classification"], "cause": e["final"]["cause_racine"],
             "statut": e["statut"], "motif": e.get("commentaire", "")} for k, e in s["conclusions"].items()]
    return {"disponible": True, "validateur": s.get("validateur"), "rows": rows,
            "goulots": [{"endpoint": g["ia"]["endpoint"], "statut": g["statut"]} for g in s.get("goulots", [])]
                       + [{"endpoint": g["endpoint"], "statut": "ajoutee"} for g in s.get("goulots_ajoutes", [])],
            "recommandations": [r["statut"] for r in s.get("recommandations", [])]}


@app.get("/api/fichier", response_class=PlainTextResponse)
def fichier(chemin: str):
    p = (ROOT / chemin).resolve()
    allowed = [(ROOT / d).resolve() for d in ("reports", "docs", "demo-out")]
    if (not any(p.is_relative_to(a) for a in allowed) or p.suffix not in {".md", ".json", ".txt"}
            or not p.is_file()):
        raise HTTPException(404, "Fichier non autorisé ou absent")
    return p.read_text()


@app.get("/")
def index():
    return FileResponse(Path(__file__).parent / "index.html")
