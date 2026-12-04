# Rapport d'analyse de performance v1 → v2

> **Généré par IA** (ollama / `qwen2.5:3b`, mode `v4`, prompt `v4`) le 2026-11-16 19:27.
> **Statut : À VALIDER par les étudiants.** Les conclusions ci-dessous ne sont pas vérifiées.

## Résumé

La version v2 de l'API e-commerce a introduit des goulots d'étranglement principalement sur les endpoints '01_Shop_Catalogue' et '05_Rapport_Ventes'. Les améliorations notables incluent une réduction du temps de réponse pour '01_Shop_Catalogue', tandis que '05_Rapport_Ventes' continue d'afficher des problèmes de contention. La version v2 ne devrait pas être livrée en production sans résolution des goulots sur ces endpoints.

## Conclusions par endpoint

| Endpoint | Classification IA | Verdict statistique | Goulot | Cause racine | Confiance |
|---|---|---|---|---|---|
| 01_Shop_Catalogue | REGRESSION_INDUITE ⚠️ | AMELIORATION | oui | 02_Recherche | haute |
| 02_Recherche | REGRESSION_INDUITE ⚠️ | REGRESSION | non | 01_Shop_Catalogue | haute |
| 03_Fiche_Produit | REGRESSION_INDUITE ⚠️ | REGRESSION | non | 02_Recherche | haute |
| 04_Commande | REGRESSION_PROBABLE | REGRESSION_PROBABLE | non | propre code | moyenne |
| 05_Rapport_Ventes | STABLE ⚠️ | NON_CONCLUANT | oui | propre code | haute |

⚠️ = l'IA s'écarte du verdict statistique : désaccord à examiner en priorité.

### 01_Shop_Catalogue

La cause de regression induite est due à la fonction '02_Recherche', qui ralentit le temps de réponse cumulé des requêtes, passant de 25.0 ms à 32.0 ms (x1.28) pour 18.8 % des requêtes.

Chiffres cités : `32.0`, `47.0`

### 02_Recherche

L'endpoint 02_Recherche a été affecté par la cause de l'élément '01_Shop_Catalogue', qui est en regression. La latence moyenne a augmenté de 32.0 ms à 20.0 ms, ce qui correspond au delta_p50_pct de 185.7 %.

Chiffres cités : `185.7`, `200.0`

### 03_Fiche_Produit

La cause de la regression induite est le '02_Recherche' avec une médiane d'attente de 18.0 ms, ce qui représente une augmentation de 2.25 par rapport à l'état précédent (8.0 ms). Cette augmentation est due au comportement irrégulier du système lorsqu'il gère la requête '02_Recherche'.

Chiffres cités : `13.0`, `11.0`, `16.0`, `18.0`

### 04_Commande

La classification est REGRESSION_PROBABLE en raison du verdict_statistique v2. Il n'y a pas de causes en regression dans les contentions_v2, et aucun constat SLA_DEPASSE ou TEMPS_DOMINANT.

Chiffres cités : `1.01`, `3.28`

### 05_Rapport_Ventes

La classification est STABLE en raison de la constante non-conclusion des verdicts statistiques. Les constats de SLA_DEPASSE et TEMPS_DOMINANT sont présents dans les constats v1 et v2, ce qui confirme l'impact sur le service.

Chiffres cités : `303.0`, `304.5`, `1263.2`, `1541.2`

## Goulots d'étranglement principaux

- **01_Shop_Catalogue** : Temps de réponse cumulé augmenté de 32.0 ms à 43.0 ms, avec une augmentation du taux d'erreur de 0% à 0%. La cause principale est la fonction '02_Recherche'.
- **05_Rapport_Ventes** : Temps de réponse cumulé augmenté de 304.5 ms à 1541.2 ms, avec une augmentation du taux d'erreur de 0% à 0%. La cause principale est le code propre.

## Recommandations

- [haute] **01_Shop_Catalogue** : Réduire la contention sur '01_Shop_Catalogue' en optimisant les requêtes de recherche pour minimiser l'utilisation du temps de réponse cumulé.
- [haute] **05_Rapport_Ventes** : Réduire la contention sur '05_Rapport_Ventes' en optimisant le code propre pour améliorer les performances et réduire les taux d'erreur.

## Limites de l'analyse

- Le verdict 'NON_CONCLUANT' sur l'endpoint '05_Rapport_Ventes' indique une incertitude sur la stabilité des performances, ce qui pourrait influencer les conclusions.
- Les taux d'erreur pour '04_Commande' sont élevés (3.28%) et nécessitent une attention particulière.

---

Tokens en entrée : 12076 | tokens en sortie : 2433 | durée totale : 362.5 s