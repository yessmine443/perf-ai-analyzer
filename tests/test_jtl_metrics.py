"""Tests unitaires du calcul des métriques à partir d'un fichier JTL fabriqué."""
import pandas as pd
import pytest

from analyzer.jtl_metrics import compute_metrics, load_jtl


@pytest.fixture
def jtl(tmp_path):
    rows = []
    t0 = 1_700_000_000_000
    for i in range(1, 101):                       # endpoint A : temps de 1 à 100 ms, 2 erreurs
        rows.append({"timeStamp": t0 + i * 1000, "elapsed": i, "label": "A",
                     "responseCode": "500" if i in (10, 20) else "200",
                     "success": "false" if i in (10, 20) else "true", "bytes": 100})
    for i in range(1, 11):                        # endpoint B : 10 requêtes à 50 ms
        rows.append({"timeStamp": t0 + i * 1000, "elapsed": 50, "label": "B",
                     "responseCode": "200", "success": "true", "bytes": 200})
    path = tmp_path / "test.jtl"
    pd.DataFrame(rows).to_csv(path, index=False)
    return path


def test_comptage_et_erreurs(jtl):
    m, _ = compute_metrics(load_jtl(jtl))
    assert m.loc["A", "samples"] == 100
    assert m.loc["A", "errors"] == 2
    assert m.loc["A", "error_rate_pct"] == 2.0
    assert m.loc["TOTAL", "samples"] == 110


def test_percentiles_methode_jmeter(jtl):
    """Méthode Weibull, celle de JMeter : p50 de 1..100 = 50,5."""
    m, _ = compute_metrics(load_jtl(jtl))
    assert m.loc["A", "p50_ms"] == 50.5
    assert m.loc["A", "max_ms"] == 100
    assert m.loc["B", "p90_ms"] == 50.0


def test_exclusion_de_la_montee_en_charge(jtl):
    """Avec 30 s de warm-up, les requêtes des 30 premières secondes sont exclues."""
    df = load_jtl(jtl, warmup_s=30)
    assert (df["t_rel_s"] >= 30).all()
    assert len(df[df["label"] == "A"]) == 70
