# Rapport d'analyse de performance v1 → v2

> **Généré par IA** (ollama / `qwen2.5:3b`, mode `complet`, prompt `v1`) le 2026-11-16 16:21.
> **Statut : À VALIDER par les étudiants.** Les conclusions ci-dessous ne sont pas vérifiées.

## Résumé

Les tests de charge ont révélé divers comportements pour chaque endpoint examiné. Les conclusions sont présentées par endpoints avec leurs verdicts statistiques, constats, causes racines et recommandations.

## Conclusions par endpoint

| Endpoint | Classification IA | Verdict statistique | Goulot | Cause racine | Confiance |
|---|---|---|---|---|---|
| 01_Shop_Catalogue | AMELIORATION | AMELIORATION | non | aucune | faible |
| 02_Recherche | REGRESSION | REGRESSION | non | aucune | faible |
| 03_Fiche_Produit | REGRESSION | REGRESSION | non | aucune | faible |
| 04_Commande | REGRESSION_PROBABLE | REGRESSION_PROBABLE | non | aucune | faible |
| 05_Rapport_Ventes | NON_CONCLUANT | NON_CONCLUANT | oui | aucune | faible |

⚠️ = l'IA s'écarte du verdict statistique : désaccord à examiner en priorité.

### 01_Shop_Catalogue

Les constats de contention indiquent que 02_Recherche est responsable du ralentissement, ce qui justifie la régression induite. Les temps de latence ont diminué significativement.

Chiffres cités : `delta_p50_pct: -28.6%`, `delta_p90_pct: -11.6%`

### 02_Recherche

Les constats de contention indiquent que 01_Shop_Catalogue est responsable du ralentissement, ce qui justifie la régression induite. Les temps de latence ont augmenté significativement.

Chiffres cités : `delta_p50_pct: 200%`, `delta_p90_pct: 233%`

### 03_Fiche_Produit

Les constats de contention indiquent que 01_Shop_Catalogue et 02_Recherche sont responsables du ralentissement, ce qui justifie la régression induite. Les temps de latence ont augmenté significativement.

Chiffres cités : `delta_p50_pct: 12.5%`, `delta_p90_pct: 40%`

### 04_Commande

Les constats de contention indiquent que 01_Shop_Catalogue et 02_Recherche sont responsables du ralentissement, ce qui justifie la régression induite. Les taux d'erreurs ont augmenté significativement.

Chiffres cités : `delta_p50_pct: 5.1%`, `delta_p90_pct: 3%`

### 05_Rapport_Ventes

Les constats de contention indiquent que 01_Shop_Catalogue et 02_Recherche sont responsables du ralentissement, ce qui justifie la régression induite. Les taux d'erreurs ont augmenté significativement.

Chiffres cités : `delta_p50_pct: 0.5%`, `delta_p90_pct: 266%`

## Goulots d'étranglement principaux

- **01_Shop_Catalogue** : Temps de réponse cumulé élevé (32.1%) et comportement irrégulier (PICS) lorsqu'il est en contention avec d'autres endpoints.
- **02_Recherche** : Temps de réponse cumulé élevé (68.9%) et comportement irrégulier (PICS) lorsqu'elle est en contention avec d'autres endpoints.

## Recommandations

- [haute] **01_Shop_Catalogue** : Amélioration des performances de l'endpoint 01_Shop_Catalogue
- [moyenne] **aucun** : Élimination du comportement irrégulier (PICS) sur les endpoints 01_Shop_Catalogue et 02_Recherche
- [moyenne] **04_Commande** : Amélioration des performances de l'endpoint 04_Commande

## Limites de l'analyse

- Les conclusions sont basées sur des constats de contention et non pas sur une analyse statistiquement fiable. Il est donc recommandé d'effectuer des tests supplémentaires pour confirmer les résultats.
- La présence de goulots indique que ces endpoints peuvent être potentiellement responsables d'autres problèmes, il serait judicieux de les surveiller de près.
- Les conclusions sur l'endpoint 05_Rapport_Ventes sont basées sur un verdict NON_CONCLUANT. Il est recommandé d'effectuer des tests supplémentaires pour confirmer ou infirmer la régression.

---

Tokens en entrée : 3642 | tokens en sortie : 1283 | durée totale : 257.2 s