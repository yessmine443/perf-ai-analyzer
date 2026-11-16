# Rapport d'analyse de performance v1 → v2

> **Généré par IA** (ollama / `qwen2.5:3b`, mode `v3`, prompt `v3`) le 2026-11-16 18:45.
> **Statut : À VALIDER par les étudiants.** Les conclusions ci-dessous ne sont pas vérifiées.

## Résumé

La version v2 de l'API e-commerce a montré des améliorations significatives pour l'endpoint 01_Shop_Catalogue, tandis que les endpoints 03_Fiche_Produit et 05_Rapport_Ventes ont démontré des performances globales stables mais avec des tendances inquiétantes. L'endpoint 02_Recherche a été la cause principale de la regression induite pour l'ensemble du système.

## Conclusions par endpoint

| Endpoint | Classification IA | Verdict statistique | Goulot | Cause racine | Confiance |
|---|---|---|---|---|---|
| 01_Shop_Catalogue | AMELIORATION | AMELIORATION | oui | propre code | haute |
| 02_Recherche | REGRESSION_INDUITE ⚠️ | REGRESSION | non | 01_Shop_Catalogue | haute |
| 03_Fiche_Produit | REGRESSION_INDUITE ⚠️ | REGRESSION | oui | 02_Recherche | haute |
| 04_Commande | REGRESSION_PROBABLE | REGRESSION_PROBABLE | non | propre code | haute |
| 05_Rapport_Ventes | NON_CONCLUANT | NON_CONCLUANT | oui | aucune | faible |

⚠️ = l'IA s'écarte du verdict statistique : désaccord à examiner en priorité.

### 01_Shop_Catalogue

La classification est AMELIORATION car etape1 vaut AMELIORATION. La cause racine est le code propre à l'endpoint.

Chiffres cités : `AMELIORATION`

### 02_Recherche

Le verdict_statistique est 'REGRESSION' et il y a une cause de contention en regression ('01_Shop_Catalogue'). Donc la classification est REGRESSION_INDUITE avec 01_Shop_Catalogue comme cause racine.

Chiffres cités : `REGRESSION`, `AMELIORATION`

### 03_Fiche_Produit

La classification est REGRESSION_INDUITE car la cause de contention '02_Recherche' a un verdict_statistique_de_la_cause de REGRESSION. L'est_goulot est vrai car types_de_constats contient SLA_DEPASSE.

Chiffres cités : `REGRESSION`, `AMELIORATION`, `STABLE`

### 04_Commande

Le verdict_statistique est REGRESSION_PROBABLE, et il n'y a aucune cause de contention en regression dans contentions_v2. La classification reste donc REGRESSION_PROBABLE avec la cause racine attribuée au code propre.

Chiffres cités : `REGRESSION_PROBABLE`, `1.01 %`, `3.28 %`

### 05_Rapport_Ventes

Le verdict statistique est NON_CONCLUANT, ce qui ne correspond pas aux règles de classification. Les constats en SLA_DEPASSE et TEMPS_DOMINANT indiquent une performance globale stable mais avec des tendances inquiétantes.

Chiffres cités : `NON_CONCLUANT`, `SLA_DEPASSE`, `TEMPS_DOMINANT`

## Goulots d'étranglement principaux

- **01_Shop_Catalogue** : Le temps de réponse moyen (p95) est tombé à 43 ms, une amélioration par rapport à la version v1.
- **02_Recherche** : La contention a augmenté pour ce dernier endpoint, avec un temps de réponse moyen (p95) de 48 ms et des taux d'erreurs restant à zéro. C'est l'origine principale de la regression induite.
- **03_Fiche_Produit** : Malgré une amélioration du temps de réponse moyen (p95) à 28 ms, le taux d'erreurs est resté constant à zéro. Cependant, la contention a augmenté pour ce dernier endpoint.
- **04_Commande** : La version v2 n'a pas amélioré significativement le temps de réponse (p95) qui est resté à 109 ms. Cependant, les taux d'erreurs ont augmenté à 3,28 %.
- **05_Rapport_Ventes** : La version v2 n'a pas amélioré significativement le temps de réponse (p95) qui est resté à 1541 ms. Cependant, les taux d'erreurs ont augmenté à 0 %.

## Recommandations

- [haute] **02_Recherche** : Réviser et optimiser le code spécifique de l'endpoint 02_Recherche pour réduire la contention.
- [moyenne] **05_Rapport_Ventes** : Continuer à surveiller les tendances des taux d'erreurs sur l'endpoint 05_Rapport_Ventes, car ils sont restés stables mais inquiétants.
- [moyenne] **04_Commande** : Continuer à surveiller les tendances des taux d'erreurs sur l'endpoint 04_Commande, car ils ont augmenté.

## Limites de l'analyse

- Le verdict 'NON_CONCLUANT' pour l'endpoint 05_Rapport_Ventes est basé sur des constats inquiétants mais non confirmés.
- Les échantillons utilisés pour les analyses sont limités, ce qui peut affecter la fiabilité des conclusions.

---

Tokens en entrée : 9173 | tokens en sortie : 1756 | durée totale : 289.0 s