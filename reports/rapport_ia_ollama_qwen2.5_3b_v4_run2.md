# Rapport d'analyse de performance v1 → v2

> **Généré par IA** (ollama / `qwen2.5:3b`, mode `v4`, prompt `v4`) le 2026-11-16 19:21.
> **Statut : À VALIDER par les étudiants.** Les conclusions ci-dessous ne sont pas vérifiées.

## Résumé

La version v2 de l'API e-commerce a introduit des goulots d'épaissesur les endpoints '01_Shop_Catalogue' et '05_Rapport_Ventes'. L'endpoint '01_Shop_Catalogue' a été affecté par une regression induite due à la fonction '02_Recherche', ralentissant le temps de réponse cumulé des requêtes. L'endpoint '05_Rapport_Ventes' est toujours en SLA_DEPASSE et TEMPS_DOMINANT, ce qui indique qu'il nécessite encore des améliorations. La version v2 n'est pas prête à être livrée car ces goulots d'épaissesur persistent.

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

- **01_Shop_Catalogue** : La cause principale est la fonction '02_Recherche', qui a ralenti le temps de réponse cumulé des requêtes, passant de 25.0 ms à 32.0 ms (x1.28) pour 18.8 % des requêtes.
- **05_Rapport_Ventes** : L'endpoint '05_Rapport_Ventes' est toujours en SLA_DEPASSE et TEMPS_DOMINANT, ce qui indique qu'il nécessite encore des améliorations.

## Recommandations

- [haute] **01_Shop_Catalogue** : Améliorer la fonction '02_Recherche' pour réduire le temps de réponse cumulé.
- [moyenne] **05_Rapport_Ventes** : Évaluer et potentiellement optimiser l'endpoint '05_Rapport_Ventes', en particulier pour réduire le temps de réponse cumulé.

## Limites de l'analyse

- Le verdict 'REGRESSION_PROBABLE' sur l'endpoint '04_Commande' n'est pas concluant, ce qui peut affecter la fiabilité de cette recommandation.
- Les constats SLA_DEPASSE et TEMPS_DOMINANT persistants sur l'endpoint '05_Rapport_Ventes' nécessitent une approche plus approfondie pour identifier les causes sous-jacentes.

---

Tokens en entrée : 12076 | tokens en sortie : 2468 | durée totale : 413.2 s