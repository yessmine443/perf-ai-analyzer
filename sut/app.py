import hashlib
import json
import os
import random
import time
from pathlib import Path
from typing import List

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

VERSION = os.getenv("APP_VERSION", "v1")
CATALOG_SIZE = int(os.getenv("CATALOG_SIZE", "400"))

app = FastAPI(title=f"ShopAPI {VERSION}")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------- Catalogue
BASE_PRODUCTS = json.loads(
    (Path(__file__).parent / "catalog.json").read_text(encoding="utf-8")
)


def build_catalog(base: list, size: int) -> list:
    """Les 20 produits Orebi + des variantes générées pour un volume réaliste."""
    rng = random.Random(42)  # graine fixe : même catalogue en v1 et en v2
    catalog = [dict(p) for p in base]
    next_id = max(p["_id"] for p in base) + 1
    while len(catalog) < size:
        src = rng.choice(base)
        p = dict(src)
        p["_id"] = next_id
        p["productName"] = f"{src['productName']} {next_id}"
        p["price"] = f"{float(src['price']) * rng.uniform(0.8, 1.3):.2f}"
        p["badge"] = rng.random() < 0.3
        catalog.append(p)
        next_id += 1
    return catalog


CATALOG = build_catalog(BASE_PRODUCTS, CATALOG_SIZE)
BY_ID = {p["_id"]: p for p in CATALOG}


def cpu_work(iterations: int) -> str:
    """Simule un traitement CPU (calcul de pertinence de la recherche)."""
    h = b"seed"
    for _ in range(iterations):
        h = hashlib.sha256(h).digest()
    return h.hex()[:8]


# ---------------------------------------------------------------- Modèles
class OrderItem(BaseModel):
    _id: int
    productId: int
    quantity: int = Field(ge=1)
    price: str


class Order(BaseModel):
    items: List[OrderItem] = Field(min_length=1)
    total: float = Field(ge=0)
    paymentMethod: str = "card"


# ---------------------------------------------------------------- Endpoints
@app.get("/api/health")
def health():
    return {"status": "ok", "version": VERSION, "products": len(CATALOG)}


@app.get("/api/products")
def list_products(page: int = 1, size: int = 12):
    # v2 : AMÉLIORATION (cache ajouté) -> plus rapide
    time.sleep(0.010 if VERSION == "v2" else 0.020)
    size = max(1, min(size, 500))
    start = (max(page, 1) - 1) * size
    return {
        "page": page,
        "size": size,
        "total": len(CATALOG),
        "items": CATALOG[start:start + size],
    }


@app.get("/api/products/{product_id}")
def get_product(product_id: int):
    time.sleep(0.005)
    product = BY_ID.get(product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="Produit introuvable")
    return product


@app.get("/api/search")
def search(q: str = ""):
    # v2 : RÉGRESSION -> algorithme de recherche 5x plus coûteux en CPU
    iterations = 25000 if VERSION == "v2" else 5000
    cpu_work(iterations)
    ql = q.lower().strip()
    matches = [
        p for p in CATALOG
        if ql in p["productName"].lower()
        or ql in p.get("cat", "").lower()
        or ql in p.get("brand", "").lower()
        or ql in p.get("color", "").lower()
    ]
    return {"q": q, "total": len(matches), "results": matches[:20]}


@app.post("/api/orders")
def create_order(order: Order):
    time.sleep(random.uniform(0.05, 0.10))
    # v2 : RÉGRESSION -> taux d'erreurs plus élevé
    error_rate = 0.04 if VERSION == "v2" else 0.005
    if random.random() < error_rate:
        raise HTTPException(status_code=500, detail="Erreur base de données")
    return {
        "order_id": f"ORB-{random.randint(100000, 999999)}",
        "status": "created",
        "total": round(order.total, 2),
        "items": len(order.items),
    }


@app.get("/api/reports/sales")
def sales_report():
    # GOULOT présent dans les DEUX versions -> goulot, PAS une régression
    delay = 0.30
    if random.random() < 0.10:
        delay += random.uniform(0.5, 1.5)
    time.sleep(delay)
    return {
        "products": len(CATALOG),
        "catalog_value": round(sum(float(p["price"]) for p in CATALOG), 2),
    }