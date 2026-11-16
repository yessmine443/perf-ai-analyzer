"""Portail de performance : un cas de test par endpoint, à partir du comparison.json d'un tir.

Fichier lu : variable PERF_COMPARISON (par défaut results/comparison.json).
"""
import json
import os
import warnings
from pathlib import Path

import pytest

COMPARISON = Path(os.getenv("PERF_COMPARISON", "results/comparison.json"))
FAIL_ON_PROBABLE = os.getenv("FAIL_ON_PROBABLE", "0") == "1"
ENDPOINTS = json.loads(COMPARISON.read_text())["endpoints"] if COMPARISON.exists() else {}

pytestmark = pytest.mark.perf


@pytest.mark.parametrize("endpoint", sorted(ENDPOINTS) or ["aucun_resultat"])
def test_pas_de_regression(endpoint, record_property):
    if not ENDPOINTS:
        pytest.skip(f"{COMPARISON} absent : lancer d'abord un tir et regression.py")

    e = ENDPOINTS[endpoint]
    lat, err = e.get("latence", {}), e.get("erreurs", {})
    verdict = e["verdict"]

    record_property("verdict", verdict)
    record_property("p50_ms", f"{lat.get('p50_v1')} -> {lat.get('p50_v2')}")
    record_property("p90_ms", f"{lat.get('p90_v1')} -> {lat.get('p90_v2')}")
    record_property("ic95_delta_p90_pct", str(lat.get("ic95_delta_p90_pct")))
    record_property("erreurs", f"{err.get('errors_v1')} -> {err.get('errors_v2')} (p = {err.get('fisher_p')})")

    message = (f"{endpoint} : {verdict} | p50 {lat.get('p50_v1')} -> {lat.get('p50_v2')} ms "
               f"({lat.get('delta_p50_pct')} %) | p90 {lat.get('p90_v1')} -> {lat.get('p90_v2')} ms "
               f"({lat.get('delta_p90_pct')} %) | erreurs {err.get('errors_v1')} -> {err.get('errors_v2')}")

    if verdict == "REGRESSION":
        pytest.fail(message)
    if verdict == "REGRESSION_PROBABLE":
        if FAIL_ON_PROBABLE:
            pytest.fail(message)
        warnings.warn(f"Régression probable, à confirmer : {message}")
