# Rapport d'analyse de performance v1 → v2

> **Généré par IA** (ollama / `qwen2.5:3b`, mode `v3`, prompt `v3`) le 2026-11-16 18:40.
> **Statut : À VALIDER par les étudiants.** Les conclusions ci-dessous ne sont pas vérifiées.

## Résumé

L'API e-commerce a été testée avec une charge de 30 utilisateurs pendant 180 secondes, révélant des améliorations notables dans l'endpoint '01_Shop_Catalogue'. Cependant, les endpoints '02_Recherche', '03_Fiche_Produit' et '05_Rapport_Ventes' montrent des tendances inquiétantes avec des p95 de 48 ms, 28 ms et 1541 ms respectivement. Les recommandations incluent d'améliorer les performances dans l'endpoint '03_Fiche_Produit'.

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

La classification est AMELIORATION en raison de l'efficacité constatée des performances. L'est-goulot est vrai car types_de_constats contient SLA_DEPASSE.

Chiffres cités : `AMELIORATION`, `SLA_DEPASSE`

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

- **02_Recherche** : Problème de contention et de dépassage du SLA.
- **03_Fiche_Produit** : Problème de contention, d'erreurs et de dépassage du SLA.
- **05_Rapport_Ventes** : Tendances inquiétantes avec des p95 élevés et des erreurs à 1.01 %.

## Recommandations

- [haute] **03_Fiche_Produit** : Améliorer les performances dans l'endpoint '03_Fiche_Produit'.
- [moyenne] **02_Recherche** : Évaluer et corriger les problèmes de contention dans l'endpoint '02_Recherche'.

## Limites de l'analyse

- Le verdict statistique pour l'endpoint '05_Rapport_Ventes' est NON_CONCLUANT, ce qui rend difficile de tirer des conclusions précises.
- Les échantillons sont limités pour certains endpoints, ce qui peut affecter la fiabilité des résultats.

---

Tokens en entrée : 9195 | tokens en sortie : 1480 | durée totale : 277.4 s