# Rapport d'analyse de performance v1 → v2

> **Généré par IA** (ollama / `qwen2.5:3b`, mode `v2`, prompt `v2`) le 2026-11-16 16:59.
> **Statut : À VALIDER par les étudiants.** Les conclusions ci-dessous ne sont pas vérifiées.

## Résumé

La version v2 de l'API e-commerce a régressé sur les endpoints 01_Shop_Catalogue, 02_Recherche et 03_Fiche_Produit, avec des améliorations notables pour 01_Shop_Catalogue. Les erreurs ont augmenté significativement pour 04_Commande. Le rapport Ventes a régressé mais l'origine exacte reste incertaine.

## Conclusions par endpoint

| Endpoint | Classification IA | Verdict statistique | Goulot | Cause racine | Confiance |
|---|---|---|---|---|---|
| 01_Shop_Catalogue | AMELIORATION | AMELIORATION | non | propre code | faible |
| 02_Recherche | REGRESSION | REGRESSION | non | propre code | faible |
| 03_Fiche_Produit | REGRESSION | REGRESSION | non | propre code | faible |
| 04_Commande | REGRESSION_PROBABLE | REGRESSION_PROBABLE | non | propre code | faible |
| 05_Rapport_Ventes | NON_CONCLUANT | NON_CONCLUANT | non | propre code | faible |

⚠️ = l'IA s'écarte du verdict statistique : désaccord à examiner en priorité.

### 01_Shop_Catalogue

L'endpoint a régressé en v2, mais il n'y a pas de constats indiquant que la lenteur est due à un autre endpoint. De plus, les tests statistiques montrent une amélioration significative avec des valeurs de p < 0,01 pour le Mann-Whitney et Fisher.

Chiffres cités : `-28.6`, `32.0`

### 02_Recherche

L'endpoint a ralenti en v2 et ses constats contiennent une contention avec l'endpoint 01_Shop_Catalogue, dont le verdict statistique est une régression. Donc, la cause probable est liée au propre code de cet endpoint (02_Recherche). Les autres endpoints ne sont pas impliqués dans cette régression.

Chiffres cités : `185.7`, `263.6`

### 03_Fiche_Produit

L'endpoint a ralenti en v2 et ses constats contiennent une contention avec l'endpoint 01_Shop_Catalogue, dont le verdict statistique est une régression. Donc, la cause probable est un changement dans le propre code de cet endpoint.

Chiffres cités : `REGRESSION`, `03_Fiche_Produit`, `REGRESSION`

### 04_Commande

L'endpoint a régressé en v2, avec une amélioration du taux d'erreurs (de 1.01% à 3.28%). Les constats de contention sont absents dans les données fournies pour l'endpoint 04_Commande. Le verdict statistique des autres endpoints indiquent que la cause probable est le propre code, sans indication de contention avec d'autres endpoints.

Chiffres cités : `3.28`

### 05_Rapport_Ventes

L'endpoint a régressé en v2 (p95 de 1541.2 ms vs 304.5 ms en v1), mais les constats contiennent des SLA_DEPASSE et TEMPS_DOMINANT, ce qui indique que l'efficacité globale est affectée par d'autres endpoints (verdicts statistiques de ces derniers : REGRESSION et REGRESSION_PROBABLE). Cependant, il n'y a pas de preuve suffisante pour conclure qu'un autre endpoint spécifique cause la régression en v2. L'incertitude persiste quant à la cause exacte de la régression.

Chiffres cités : `1541.2`, `304.5`

## Goulots d'étranglement principaux

- **02_Recherche** : Ralentit en v2, causée par le propre code de cet endpoint et la contention avec 01_Shop_Catalogue.
- **03_Fiche_Produit** : Ralentit en v2, causée par le propre code de cet endpoint et la contention avec 01_Shop_Catalogue et 02_Recherche.

## Recommandations

- [haute] **02_Recherche** : Évaluer les changements apportés au code dans l'endpoint 02_Recherche pour identifier les causes précises de la régression.
- [moyenne] **03_Fiche_Produit** : Analyser et optimiser le code de l'endpoint 03_Fiche_Produit, en particulier dans ses interactions avec 01_Shop_Catalogue et 02_Recherche.
- [basse] **04_Commande** : Continuer à surveiller les performances de l'endpoint 04_Commande, en particulièrement la régression des erreurs.

## Limites de l'analyse

- Les conclusions pour les endpoints 02_Recherche et 03_Fiche_Produit sont basées sur une confiance faible, en raison des verdicts PROBABLE ou NON_CONCLUANT.
- Pour l'endpoint 05_Rapport_Ventes, la cause exacte de la régression reste incertaine.

---

Tokens en entrée : 9491 | tokens en sortie : 1407 | durée totale : 296.8 s