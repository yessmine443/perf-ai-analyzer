"""Tests fonctionnels de l'API (système sous test), versions v1 et v2."""
import importlib
import random

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(params=["v1", "v2"])
def api(request, monkeypatch):
    monkeypatch.setenv("APP_VERSION", request.param)
    import sut.app as module
    module = importlib.reload(module)       # relit APP_VERSION
    return request.param, TestClient(module.app)


COMMANDE = {"items": [{"productId": 1001, "quantity": 1, "price": "35.00"}],
            "total": 35, "paymentMethod": "card"}


def test_sante_et_bonne_version(api):
    version, client = api
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["version"] == version
    assert r.json()["products"] == 400


def test_liste_paginee(api):
    _, client = api
    r = client.get("/api/products?page=2&size=12")
    assert r.status_code == 200
    assert len(r.json()["items"]) == 12


def test_fiche_produit_et_produit_inconnu(api):
    _, client = api
    assert client.get("/api/products/1001").json()["productName"] == "Cap for Boys"
    assert client.get("/api/products/99999").status_code == 404


def test_recherche(api):
    _, client = api
    r = client.get("/api/search?q=bag").json()
    assert r["total"] > 0
    assert all("bag" in (p["productName"] + p["cat"]).lower() for p in r["results"])


def test_commande_invalide_refusee(api):
    _, client = api
    assert client.post("/api/orders", json={"items": [], "total": 0}).status_code == 422


def test_commande_valide(api, monkeypatch):
    _, client = api
    monkeypatch.setattr(random, "random", lambda: 0.99)    # jamais d'erreur injectée
    r = client.post("/api/orders", json=COMMANDE)
    assert r.status_code == 200
    assert r.json()["order_id"].startswith("ORB-")


def test_erreur_injectee_seulement_en_v2(api, monkeypatch):
    """Tirage à 0,02 : sous le taux v2 (4 %), au-dessus du taux v1 (0,5 %)."""
    version, client = api
    monkeypatch.setattr(random, "random", lambda: 0.02)
    attendu = 500 if version == "v2" else 200
    assert client.post("/api/orders", json=COMMANDE).status_code == attendu
