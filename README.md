# perf-ai-analyzer — Sujet 11 : analyse des résultats de performance et détection de régressions par IA

Projet de test logiciel assisté par l'IA .

Une chaîne complète qui :

1. mesure les performances de deux versions d'une boutique en ligne (v1 et v2) avec **JMeter** ;
2. calcule les métriques (p50, p90, p95, p99, débit, taux d'erreurs) avec **Python / pandas** ;
3. détecte les **régressions** avec des tests statistiques (Mann-Whitney, Fisher, bootstrap) ;
4. identifie les **goulots d'étranglement** et les contentions entre endpoints ;
5. fait rédiger un **rapport par une IA locale** (Ollama, Qwen 2.5 3B) ;
6. **évalue** ce rapport automatiquement, puis le fait **valider par un humain** ;
7. affiche les résultats dans **Grafana** et bloque la livraison en **CI** (GitHub Actions) si une régression est détectée.

Principe : **Python calcule, les statistiques décident, l'IA rédige un brouillon, l'humain valide.**

## Résultats principaux

| Endpoint | Changement injecté en v2 | Verdict statistique |
|---|---|---|
| `01_Shop_Catalogue` | Plus rapide | AMELIORATION (p50 −28,6 %) |
| `02_Recherche` | Calcul CPU ×5 | REGRESSION (p50 ×3) |
| `03_Fiche_Produit` | Aucun | REGRESSION induite par la recherche (contention CPU) |
| `04_Commande` | Erreurs 0,5 % → 4 % | REGRESSION_PROBABLE (Fisher p = 0,047) |
| `05_Rapport_Ventes` | Aucun (lent dans les deux versions) | NON_CONCLUANT ; goulot permanent hors SLA |

- Détection statistique : **5 verdicts sur 5** conformes à la vérité terrain.
- Brouillon de l'IA : **8,5 / 13** contre la grille attendue, **1 chiffre inventé**, **10 contradictions**, **100 %** des verdicts recopiés sans analyse propre.

## Système sous test

- **Backend** : API FastAPI (`sut/app.py`), version choisie par la variable `APP_VERSION` (v1 ou v2). Les changements entre v1 et v2 sont injectés volontairement et décrits dans `docs/verite_terrain.md`.
- **Frontend** : [Orebi](https://github.com/noorjsdivs/orebishopping) (React + Vite), adapté pour appeler l'API au lieu de données statiques.

| Endpoint | Rôle dans la boutique |
|---|---|
| `GET /api/products?page=&size=` | Liste des produits (page Shop) |
| `GET /api/products/{id}` | Fiche produit |
| `GET /api/search?q=` | Barre de recherche |
| `POST /api/orders` | Paiement |
| `GET /api/reports/sales` | Rapport des ventes (administration) |

## Prérequis

Testé sur Ubuntu (8 cœurs, 14 Go de RAM).

| Outil | Version | Usage |
|---|---|---|
| Python | 3.10 ou plus | API et analyse |
| Java | 17 ou plus | JMeter |
| JMeter | 5.6.3 | Tests de charge |
| Node.js + pnpm | Node 18 ou plus | Frontend (facultatif pour la démo) |
| Ollama | 0.32 ou plus | IA locale (facultatif) |
| Docker + Docker Compose | — | Grafana (facultatif) |

## Installation

```bash
git clone https://github.com/<compte>/perf-ai-analyzer.git
cd perf-ai-analyzer
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

JMeter 5.6.3 :

```bash
cd ~
wget https://archive.apache.org/dist/jmeter/binaries/apache-jmeter-5.6.3.tgz
tar -xzf apache-jmeter-5.6.3.tgz
export PATH="$HOME/apache-jmeter-5.6.3/bin:$PATH"
jmeter -v
```

IA locale (facultatif) :

```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama pull qwen2.5:3b
```

## Démonstration rapide : toute la chaîne en une commande

```bash
./ci/pipeline.sh                                        # v1 -> v2 : échec attendu (régressions)
BASELINE=v1 CANDIDATE=v1 OUT=ci-results-aa ./ci/pipeline.sh   # test A/A : succès attendu
RUN_AI=1 ./ci/pipeline.sh                               # avec le brouillon de rapport IA
```

Durée : environ 8 minutes (deux tirs de 3 minutes). Les résultats sont dans `ci-results/` (`summary.md`, `comparison.json`, rapports HTML JMeter).
Code de sortie : `1` si une régression est détectée, `0` sinon.

## Démonstration détaillée, étape par étape

### 1. Lancer les deux versions de l'API (deux terminaux)

```bash
APP_VERSION=v1 uvicorn sut.app:app --port 8001
APP_VERSION=v2 uvicorn sut.app:app --port 8002
```

Vérification : `curl http://localhost:8002/api/health` doit répondre `"version":"v2"`.

### 2. (Facultatif) Lancer la boutique Orebi

```bash
cd frontend
pnpm install
pnpm dev --mode v1    # ou --mode v2
```

### 3. Tests de charge (30 utilisateurs, 3 minutes, v1 puis v2)

```bash
./jmeter/run_test.sh v1 && sleep 20 && ./jmeter/run_test.sh v2
```

### 4. Métriques, régressions, goulots

```bash
python analyzer/jtl_metrics.py results/v1/v1.jtl --warmup 30 --out results/v1/metrics.json
python analyzer/jtl_metrics.py results/v2/v2.jtl --warmup 30 --out results/v2/metrics.json
python analyzer/regression.py results/v1/v1.jtl results/v2/v2.jtl --warmup 30 --out results/comparison.json
python analyzer/bottlenecks.py results/v1/v1.jtl --out results/v1/bottlenecks.json
python analyzer/bottlenecks.py results/v2/v2.jtl --out results/v2/bottlenecks.json
```

Vérification des calculs contre JMeter :

```bash
python analyzer/jtl_metrics.py results/v1/v1.jtl --warmup 0 --check-html results/v1/html/statistics.json
```

### 5. Rapport IA, puis validation

```bash
python analyzer/ai_report.py --provider ollama --model qwen2.5:3b
python analyzer/validate_ai.py reports/rapport_ia_ollama_qwen2.5_3b.json --out reports/validation_auto_ollama_qwen2.5_3b.json
python analyzer/human_review.py review reports/rapport_ia_ollama_qwen2.5_3b.json
python analyzer/human_review.py render reports/rapport_ia_ollama_qwen2.5_3b.json
```

Le rapport de l'IA est un **brouillon** ; seul `reports/rapport_final_valide_*.md` est diffusé.

### 6. Tableau de bord Grafana

```bash
docker compose -f monitoring/docker-compose.yml up -d
python analyzer/load_grafana.py
```

Ouvrir http://localhost:3001/d/perf-v1-v2 (identifiant `admin`, mot de passe `admin`).

## Intégration continue

`.github/workflows/perf.yml` exécute `ci/pipeline.sh` à chaque push et pull request. Le build **échoue** si un endpoint est en `REGRESSION` ; `REGRESSION_PROBABLE` produit un avertissement. Lancement manuel, par exemple pour un test A/A :

```bash
gh workflow run perf.yml -f candidate=v1
```

La décision de la CI est **statistique** ; le rapport de l'IA n'est jamais utilisé pour décider.

## Structure du dépôt

| Chemin | Rôle |
|---|---|
| `sut/app.py`, `sut/catalog.json` | API testée (v1/v2) et catalogue |
| `frontend/` | Boutique Orebi adaptée |
| `jmeter/` | Plan de test, mots-clés, script de lancement |
| `analyzer/jtl_metrics.py` | Métriques |
| `analyzer/regression.py` | Détection de régressions |
| `analyzer/bottlenecks.py` | Goulots et contention |
| `analyzer/ai_report.py` | Rapport rédigé par l'IA |
| `analyzer/validate_ai.py` | Évaluation automatique de l'IA |
| `analyzer/human_review.py` | Validation humaine et rapport final |
| `analyzer/load_grafana.py`, `monitoring/` | Grafana |
| `analyzer/ci_summary.py`, `ci/pipeline.sh`, `.github/workflows/` | Intégration continue |
| `docs/verite_terrain.md` | Changements injectés (jamais transmis à l'IA) |
| `docs/grille_attendue.json` | Réponses attendues pour noter l'IA |
| `docs/journal_prompts.md` | Journal de prompts |
| `reports/` | Brouillons IA, évaluations, rapport validé |

## Limites connues

- Tests de 3 minutes : la régression d'erreurs de la commande reste « probable » (puissance statistique limitée).
- Application simulée (attentes et calculs artificiels, pas de vraie base de données).
- Petit modèle d'IA local, choisi pour la confidentialité et l'absence de clé d'API ; ses conclusions ne valent pas pour des modèles plus grands.
- La contention est mesurée par corrélation ; seule une expérience avec plusieurs processus prouverait la causalité.

## Crédits

Frontend basé sur [Orebi](https://github.com/noorjsdivs/orebishopping) de noorjsdivs.

## Interface de démonstration

Une page web permet de lancer chaque étape par un bouton et d'en voir le résultat : appels v1/v2, tests pytest, analyse, chaîne courte, test A/A, scores de l'IA, validation humaine.

```bash
source .venv/bin/activate
python -m uvicorn demo.server:app --port 8500
```

Puis ouvrir http://localhost:8500 (les API v1 et v2 doivent tourner sur les ports 8001 et 8002). Les fichiers produits pendant la démo vont dans `demo-out/`.
