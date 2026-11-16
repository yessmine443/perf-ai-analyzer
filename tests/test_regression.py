"""Tests unitaires du détecteur de régressions, sur des données fabriquées dont la réponse est connue."""
import numpy as np
import pytest

from analyzer.regression import compare_errors, compare_latency


def latences(n, moyenne, ecart, rng):
    return np.clip(rng.normal(moyenne, ecart, n).round(), 1, None)


def avec_pics(n, taux, rng):
    """Deux régimes, comme 05_Rapport_Ventes : ~303 ms, plus des pics de 0,5 à 1,5 s."""
    base = rng.normal(303, 1.5, n)
    pics = rng.random(n) < taux
    base[pics] += rng.uniform(500, 1500, pics.sum())
    return base.round()


def test_regression_forte_detectee():
    rng = np.random.default_rng(1)
    r = compare_latency(latences(1000, 10, 2, rng), latences(1000, 30, 6, rng))
    assert r["verdict"] == "REGRESSION"


def test_amelioration_detectee():
    rng = np.random.default_rng(2)
    r = compare_latency(latences(1000, 10, 2, rng), latences(1000, 7, 1.4, rng))
    assert r["verdict"] == "AMELIORATION"


def test_test_aa_pas_de_fausse_alerte():
    """Même distribution des deux côtés : aucune régression ne doit être annoncée."""
    rng = np.random.default_rng(3)
    r = compare_latency(latences(1000, 100, 10, rng), latences(1000, 100, 10, rng))
    assert r["verdict"] == "STABLE"


def test_pics_aleatoires_pas_de_faux_positif():
    """Le piège de l'itération 1 : la proportion de pics varie par hasard, le p90 explose."""
    rng = np.random.default_rng(4)
    r = compare_latency(avec_pics(140, 0.07, rng), avec_pics(140, 0.12, rng))
    assert r["verdict"] in ("NON_CONCLUANT", "STABLE")


def test_trop_peu_de_mesures():
    rng = np.random.default_rng(5)
    r = compare_latency(latences(10, 10, 2, rng), latences(10, 30, 6, rng))
    assert r["verdict"] == "INSUFFISANT"


def test_hausse_forte_des_erreurs():
    assert compare_errors(0, 1000, 50, 1000)["verdict"] == "REGRESSION"


def test_petite_variation_des_erreurs_ignoree():
    assert compare_errors(5, 1000, 6, 1000)["verdict"] == "STABLE"


def test_cas_reel_de_la_commande():
    """Reproduit le cas mesuré sur la VM : 4 -> 13 erreurs sur 396 commandes."""
    r = compare_errors(4, 396, 13, 396)
    assert r["verdict"] == "REGRESSION_PROBABLE"
    assert r["fisher_p"] == pytest.approx(0.0467, abs=0.001)
