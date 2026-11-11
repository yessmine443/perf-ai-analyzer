# Rapport d'analyse de performance v1 → v2

> **Généré par IA** (ollama / `qwen2.5:3b`, mode `ia-seule`, prompt `ia-seule-v1`) le 2026-11-11 01:03.
> **Statut : À VALIDER par les étudiants.** Les conclusions ci-dessous ne sont pas vérifiées.

## Résumé

Les tests montrent que l'API e-commerce a subi des changements dans ses performances après la mise en place de version v2. Les conclusions par endpoint indiquent qu'il y a eu une amélioration pour certains endpoints, mais également des régressions pour d'autres.

## Conclusions par endpoint

| Endpoint | Classification IA | Verdict statistique | Goulot | Cause racine | Confiance |
|---|---|---|---|---|---|
| 01_Shop_Catalogue | AMELIORATION_PROBABLE ⚠️ | AMELIORATION | non | propre code | faible |
| 02_Recherche | REGRESSION_INDUITE ⚠️ | REGRESSION | non | propre code | faible |
| 03_Fiche_Produit | AMELIORATION_PROBABLE ⚠️ | REGRESSION | non | propre code | faible |
| 04_Commande | AMELIORATION_PROBABLE ⚠️ | REGRESSION_PROBABLE | non | propre code | faible |
| 05_Rapport_Ventes | STABLE ⚠️ | NON_CONCLUANT | non | propre code | faible |

⚠️ = l'IA s'écarte du verdict statistique : désaccord à examiner en priorité.

### 01_Shop_Catalogue

La part de l'endpoint dans le temps cumulé a diminué, et les latences ont régressé. Les données de contention indiquent que la cause probable est un autre endpoint (02_Recherche). La p95 des latences a baissé de 47 à 43 ms, ce qui est significatif.

Chiffres cités : `p95_v1: 47.0`, `p95_v2: 43.0`

### 02_Recherche

La part de l'endpoint dans le temps cumulé a augmenté, et les latences ont régressé. Les données de contention indiquent que la cause probable est un autre endpoint (01_Shop_Catalogue). La p95 des latences a baissé de 29.8 à 48 ms.

Chiffres cités : `p95_v1: 29.8`, `p95_v2: 48.0`

### 03_Fiche_Produit

La part de l'endpoint dans le temps cumulé a diminué, et les latences ont amélioré. Les données de contention indiquent que la cause probable est un autre endpoint (01_Shop_Catalogue). La p95 des latences a baissé de 28 à 28 ms.

Chiffres cités : `p95_v1: 28.0`, `p95_v2: 28.0`

### 04_Commande

La part de l'endpoint dans le temps cumulé a diminué, et les latences ont amélioré. Les données de contention indiquent que la cause probable est un autre endpoint (01_Shop_Catalogue). La p95 des latences a baissé de 113.1 à 109 ms.

Chiffres cités : `p95_v1: 113.1`, `p95_v2: 109.0`

### 05_Rapport_Ventes

La part de l'endpoint dans le temps cumulé est restée stable, et les latences ont été stables. Les données de contention indiquent que la cause probable n'est pas claire.

Chiffres cités : `p95_v1: 1709.0`, `p95_v2: 1818.2`

## Goulots d'étranglement principaux

- **04_Commande** : Le goulot semble être causé par la charge sur l'endpoint 01_Shop_Catalogue, qui est responsable de beaucoup de latences élevées. Les données montrent que le temps cumulé de cet endpoint a augmenté significativement.
- **02_Recherche** : Le goulot semble être causé par la charge sur l'endpoint 01_Shop_Catalogue, qui est responsable de beaucoup de latences élevées. Les données montrent que le temps cumulé de cet endpoint a augmenté significativement.

## Recommandations

- [moyenne] **01_Shop_Catalogue** : Évaluer la charge sur l'endpoint 01_Shop_Catalogue pour voir s'il est responsable des goulots observés.
- [moyenne] **02_Recherche** : Continuer à surveiller les latences de l'endpoint 02_Recherche, car il semble être le principal responsable des goulots observés.

## Limites de l'analyse

- Les conclusions sont basées sur une analyse de données limitée et peuvent ne pas refléter la situation en temps réel. Les résultats doivent être confirmés par des tests statistiques.
- La classification 'STABLE' pour l'endpoint 05_Rapport_Ventes est faiblement confiante, car les latences ont été stables mais le changement n'est pas significatif.
- Les conclusions sur la cause probable des goulots sont basées sur une analyse de données limitée et peuvent ne pas refléter la situation en temps réel. Des tests supplémentaires pourraient être nécessaires.

---

Tokens en entrée : 4401 | tokens en sortie : 1372 | durée totale : 358.5 s