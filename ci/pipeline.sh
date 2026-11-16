#!/usr/bin/env bash
# Étape 9 : chaîne complète de test de performance, identique en local et en CI.
set -uo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

BASELINE="${BASELINE:-v1}"
CANDIDATE="${CANDIDATE:-v2}"
USERS="${USERS:-30}"
RAMPUP="${RAMPUP:-30}"
DURATION="${DURATION:-180}"
WARMUP="${WARMUP:-30}"
RUN_AI="${RUN_AI:-0}"
FAIL_ON_PROBABLE="${FAIL_ON_PROBABLE:-0}"
OUT="${OUT:-$ROOT/ci-results}"
JMETER="${JMETER:-jmeter}"
if [ -x "$ROOT/.venv/bin/python" ]; then PY="${PYTHON:-$ROOT/.venv/bin/python}"; else PY="${PYTHON:-python}"; fi

# Protection contre un JRE_HOME invalide (cas rencontré sur la VM)
if [ -n "${JRE_HOME:-}" ] && [ ! -x "$JRE_HOME/bin/java" ]; then unset JRE_HOME; fi

API_PID=""
stop_api() { if [ -n "$API_PID" ]; then kill "$API_PID" 2>/dev/null; wait "$API_PID" 2>/dev/null; API_PID=""; fi; }
trap stop_api EXIT

start_api() {  # $1 = version, $2 = port
  APP_VERSION="$1" "$PY" -m uvicorn sut.app:app --port "$2" --log-level warning \
    > "$OUT/api_$1_$2.log" 2>&1 &
  API_PID=$!
  for _ in $(seq 1 30); do
    if curl -sf "http://localhost:$2/api/health" | grep -q "\"version\":\"$1\""; then return 0; fi
    sleep 1
  done
  echo "ERREUR : l'API $1 ne répond pas sur le port $2"; exit 3
}

run_load() {  # $1 = nom (baseline|candidate), $2 = port
  mkdir -p "$OUT/$1"
  "$JMETER" -n -t "$ROOT/jmeter/shop_load_test.jmx" \
    -Jhost=localhost -Jport="$2" \
    -Jusers="$USERS" -Jrampup="$RAMPUP" -Jduration="$DURATION" \
    -Jjmeter.save.saveservice.output_format=csv \
    -Jjmeter.save.saveservice.timestamp_format=ms \
    -l "$OUT/$1/$1.jtl" -j "$OUT/$1/jmeter.log" -e -o "$OUT/$1/html" > "$OUT/$1/jmeter_console.log"
}

rm -rf "$OUT"; mkdir -p "$OUT"
echo "=== Chaîne de performance : $BASELINE -> $CANDIDATE ($USERS utilisateurs, $DURATION s) ==="

echo ">>> [1/6] Tir de référence ($BASELINE)"
start_api "$BASELINE" 8101; run_load baseline 8101; stop_api
sleep 15

echo ">>> [2/6] Tir candidat ($CANDIDATE)"
start_api "$CANDIDATE" 8102; run_load candidate 8102; stop_api

echo ">>> [3/6] Métriques et goulots"
for n in baseline candidate; do
  "$PY" analyzer/jtl_metrics.py "$OUT/$n/$n.jtl" --warmup "$WARMUP" --out "$OUT/$n/metrics.json" > /dev/null
  "$PY" analyzer/bottlenecks.py "$OUT/$n/$n.jtl" --warmup "$WARMUP" --out "$OUT/$n/bottlenecks.json" > /dev/null
done

echo ">>> [4/6] Détection de régressions"
"$PY" analyzer/regression.py "$OUT/baseline/baseline.jtl" "$OUT/candidate/candidate.jtl" \
  --warmup "$WARMUP" --out "$OUT/comparison.json"
REG_CODE=$?

AI_VALIDATION=""
if [ "$RUN_AI" = "1" ]; then
  echo ">>> [5/6] Rapport IA (brouillon, non bloquant)"
  if curl -sf http://localhost:11434 > /dev/null; then
    "$PY" analyzer/ai_report.py --comparison "$OUT/comparison.json" \
      --bottlenecks-v1 "$OUT/baseline/bottlenecks.json" \
      --bottlenecks-v2 "$OUT/candidate/bottlenecks.json" --outdir "$OUT/ai" || echo "Rapport IA en échec (ignoré)"
    RAPPORT="$(ls "$OUT"/ai/rapport_ia_*.json 2>/dev/null | head -n 1)"
    if [ -n "$RAPPORT" ] && [ "$BASELINE" = "v1" ] && [ "$CANDIDATE" = "v2" ]; then
      AI_VALIDATION="$OUT/ai/validation_auto.json"
      "$PY" analyzer/validate_ai.py "$RAPPORT" --digest "$OUT/ai/digest.json" \
        --out "$AI_VALIDATION" > /dev/null || AI_VALIDATION=""
    fi
  else
    echo "Ollama indisponible : rapport IA ignoré"
  fi
else
  echo ">>> [5/6] Rapport IA désactivé (RUN_AI=0)"
fi

echo ">>> [6/6] Résumé"
EXTRA=()
[ -n "$AI_VALIDATION" ] && EXTRA+=(--ai-validation "$AI_VALIDATION")
[ "$FAIL_ON_PROBABLE" = "1" ] && EXTRA+=(--fail-on-probable)
"$PY" analyzer/ci_summary.py --comparison "$OUT/comparison.json" \
  --baseline "$BASELINE" --candidate "$CANDIDATE" --out "$OUT/summary.md" "${EXTRA[@]}"

if [ "$REG_CODE" -gt 1 ]; then echo "ERREUR technique de l'analyse (code $REG_CODE)"; exit "$REG_CODE"; fi

echo ">>> Portail de performance (pytest)"
PERF_COMPARISON="$OUT/comparison.json" FAIL_ON_PROBABLE="$FAIL_ON_PROBABLE" \
  "$PY" -m pytest -m perf -q -p no:cacheprovider --junitxml="$OUT/junit_perf.xml"
GATE_CODE=$?
if [ "$GATE_CODE" -eq 0 ]; then echo "✅ Portail de performance : SUCCÈS"; exit 0; fi
if [ "$GATE_CODE" -eq 1 ]; then echo "❌ Portail de performance : ÉCHEC"; exit 1; fi
echo "ERREUR technique de pytest (code $GATE_CODE)"; exit "$GATE_CODE"
