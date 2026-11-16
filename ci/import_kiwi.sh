#!/usr/bin/env bash
# Importe dans Kiwi TCMS (sur la VM) les rapports JUnit d'une exécution GitHub Actions.
# Usage : ./ci/import_kiwi.sh [ID_EXECUTION] [VERSION_CANDIDATE]
#   sans ID : dernière exécution du workflow ; VERSION_CANDIDATE : v2 (défaut) ou v1 (test A/A)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="$ROOT/.venv/bin/python"
RUN_ID="${1:-$(gh run list --workflow=perf.yml --limit 1 --json databaseId -q '.[0].databaseId')}"
VERSION="${2:-v2}"
LABEL="$(gh run view "$RUN_ID" --json number,event -q '"#\(.number) (\(.event))"')"
DEST="/tmp/perf-run-$RUN_ID"

rm -rf "$DEST"
gh run download "$RUN_ID" -n perf-results -D "$DEST"
echo "Artefacts de l'exécution GitHub $LABEL téléchargés dans $DEST"

if [ -f "$DEST/test-reports/junit_unitaires.xml" ]; then
  "$PY" "$ROOT/analyzer/kiwi_sync.py" --junit "$DEST/test-reports/junit_unitaires.xml" \
    --plan "Tests unitaires et fonctionnels" --plan-type Unit --priority P3 \
    --build "GitHub $LABEL"
fi

if [ -f "$DEST/ci-results/junit_perf.xml" ]; then
  if [ "$VERSION" = "v1" ]; then PLAN="Portail de performance (test A/A)"; else PLAN="Portail de performance v1 → v2"; fi
  "$PY" "$ROOT/analyzer/kiwi_sync.py" --junit "$DEST/ci-results/junit_perf.xml" \
    --plan "$PLAN" --version "$VERSION" --build "GitHub $LABEL"
fi
