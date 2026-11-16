# Rapport d'analyse de performance v1 → v2

> **Généré par IA** (ollama / `qwen2.5:3b`, mode `v3`, prompt `v3`) le 2026-11-16 18:52.
> **Statut : À VALIDER par les étudiants.** Les conclusions ci-dessous ne sont pas vérifiées.

## Résumé

La version v2 de l'API e-commerce a amélioré les performances pour l'endpoint 01_Shop_Catalogue, mais induit des problèmes dans 02_Recherche et 03_Fiche_Produit. Les endpoints 04_Commande et 05_Rapport_Ventes restent en dehors du SLA avec une tendance à la hausse.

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

- **02_Recherche** : Problème induit par le code propre, entraînant des retards et des erreurs.
- **03_Fiche_Produit** : Problème induit par le code propre, entraînant des retards et une augmentation du temps dominant.

## Recommandations

- [haute] **02_Recherche** : Réviser le code de l'endpoint 02_Recherche pour réduire les retards.
- [moyenne] **03_Fiche_Produit** : Analyser et optimiser la performance du code propre dans l'endpoint 03_Fiche_Produit pour réduire le temps dominant.

## Limites de l'analyse

- Le verdict de REGRESSION_INDUITE pour l'endpoint 02_Recherche est basé sur une analyse limitée des données, ce qui rend la conclusion non_concluante.
- La classification NON_CONCLUANT pour l'endpoint 05_Rapport_Ventes indique que les tendances de performance sont inquiétantes mais qu'il n'y a pas encore suffisamment de données pour en tirer une conclusion définitive.

---

Tokens en entrée : 9173 | tokens en sortie : 1418 | durée totale : 234.7 s