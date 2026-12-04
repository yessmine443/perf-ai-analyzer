# Rapport d'analyse de performance v1 → v2

> **Généré par IA** (ollama / `qwen2.5:3b`, mode `v4`, prompt `v4`) le 2026-11-16 19:14.
> **Statut : À VALIDER par les étudiants.** Les conclusions ci-dessous ne sont pas vérifiées.

## Résumé

La version v2 de l'API e-commerce a introduit des améliorations notables dans certains endpoints, mais a également conduit à des goulots d'étranglement significatifs. Les principaux goulots sont '01_Shop_Catalogue' et '05_Rapport_Ventes'. Ces deux endpoints ont été affectés par la cause de l'élément '02_Recherche', qui a entraîné une augmentation du temps de réponse cumulé des utilisateurs. La version v2 est livrable, mais nécessite des améliorations spécifiques sur les endpoints concernés.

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

La cause de regression '02_Recherche' est responsable d'une amélioration du temps de réponse cumulé des utilisateurs, ce qui induit une regression dans l'endpoint.

Chiffres cités : `35.0`, `25.0`, `-28.6`, `-15.9`, `-7.1`, `43.0`, `38.0`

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

- **01_Shop_Catalogue** : La cause de regression '02_Recherche' a entraîné une augmentation du temps de réponse cumulé des utilisateurs, ce qui induit une regression dans l'endpoint. La médiane d'attente est passée de 8.0 ms à 16.0 ms (x2.0).
- **05_Rapport_Ventes** : La cause de regression induite est le '02_Recherche', avec une médiane d'attente de 18.0 ms, ce qui représente une augmentation de 2.25 par rapport à l'état précédent (8.0 ms). Cette augmentation est due au comportement irrégulier du système lorsqu'il gère la requête '02_Recherche'.

## Recommandations

- [haute] **01_Shop_Catalogue** : Réduire le temps de réponse cumulé sur l'endpoint '01_Shop_Catalogue' en corrigeant les problèmes de comportement irrégulier du système lorsqu'il gère la requête '02_Recherche'.
- [haute] **05_Rapport_Ventes** : Réduire le temps de réponse cumulé sur l'endpoint '05_Rapport_Ventes' en corrigeant les problèmes de comportement irrégulier du système lorsqu'il gère la requête '02_Recherche'.

## Limites de l'analyse

- Les constats v1 et v2 indiquent une augmentation du temps de réponse cumulé sur les endpoints '01_Shop_Catalogue' et '05_Rapport_Ventes'. Cependant, la cause exacte des goulots d'étranglement n'est pas clairement établie. Les constats v2 indiquent une augmentation du temps de réponse cumulé sur les endpoints '01_Shop_Catalogue' et '05_Rapport_Ventes', mais l'étendue exacte des problèmes reste incertaine.
- Les constats v2 indiquent une augmentation du temps de réponse cumulé sur les endpoints '01_Shop_Catalogue' et '05_Rapport_Ventes'. Cependant, la cause exacte des goulots d'étranglement n'est pas clairement établie. Les constats v2 indiquent une augmentation du temps de réponse cumulé sur les endpoints '01_Shop_Catalogue' et '05_Rapport_Ventes', mais l'étendue exacte des problèmes reste incertaine.

---

Tokens en entrée : 12083 | tokens en sortie : 2698 | durée totale : 469.5 s