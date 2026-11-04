# Vérité terrain (changements injectés v1 -> v2)

| Endpoint | Changement v2 | Type attendu |
|---|---|---|
| GET /api/products | 20 ms -> 10 ms | Amélioration |
| GET /api/products/{id} | Aucun | Stable |
| GET /api/search | CPU x5 | Régression latence (forte) |
| POST /api/orders | Erreurs 0,5 % -> 4 % | Régression taux d'erreurs |
| GET /api/reports/sales | Aucun (lent dans les 2 versions) | Goulot, PAS une régression |