#!/usr/bin/env bash
set -euo pipefail

VERSION="${1:?Usage : ./jmeter/run_test.sh v1|v2}"
case "$VERSION" in
  v1) PORT=8001 ;;
  v2) PORT=8002 ;;
  *) echo "Version inconnue : $VERSION (v1 ou v2)"; exit 1 ;;
esac

USERS="${USERS:-30}"
RAMPUP="${RAMPUP:-30}"
DURATION="${DURATION:-180}"

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/results/$VERSION"

# Sécurité : vérifier que la bonne version répond sur le bon port
if ! curl -sf "http://localhost:$PORT/api/health" | grep -q "\"version\":\"$VERSION\""; then
  echo "ERREUR : l'API $VERSION ne répond pas sur le port $PORT"
  exit 1
fi

rm -rf "$OUT"
mkdir -p "$OUT"

echo ">>> Test $VERSION : $USERS utilisateurs, montée $RAMPUP s, durée $DURATION s (port $PORT)"

jmeter -n -t "$ROOT/jmeter/shop_load_test.jmx" \
  -Jhost=localhost -Jport="$PORT" \
  -Jusers="$USERS" -Jrampup="$RAMPUP" -Jduration="$DURATION" \
  -Jjmeter.save.saveservice.output_format=csv \
  -Jjmeter.save.saveservice.timestamp_format=ms \
  -l "$OUT/$VERSION.jtl" \
  -j "$OUT/jmeter.log" \
  -e -o "$OUT/html"

echo ">>> Terminé. JTL : $OUT/$VERSION.jtl"
echo ">>> Rapport HTML : $OUT/html/index.html"
