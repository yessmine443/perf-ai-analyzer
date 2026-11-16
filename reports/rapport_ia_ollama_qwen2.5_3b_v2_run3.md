# Rapport d'analyse de performance v1 → v2

> **Généré par IA** (ollama / `qwen2.5:3b`, mode `v2`, prompt `v2`) le 2026-11-16 17:06.
> **Statut : À VALIDER par les étudiants.** Les conclusions ci-dessous ne sont pas vérifiées.

## Résumé

La version v2 de l'API e-commerce a régressé pour les endpoints 01_Shop_Catalogue et 03_Fiche_Produit, tandis qu'elle a amélioré 01_Shop_Catalogue. Les autres endpoints ont des constats indiquant une contention avec d'autres endpoints ou des erreurs. La version v2 doit être livrée avec attention en raison de ces régressions et des incertitudes.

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

L'endpoint a réduit son temps de latence et ses taux d'erreurs sont restés stables. Ses constats indiquent une contention avec l'endpoint 02_Recherche, mais le verdict statistique pour cet endpoint est une regression ce qui ne permet pas de conclure sur la cause racine de l'amélioration de l'endpoint 01_Shop_Catalogue.

Chiffres cités : `-28.6`, `-7.1`

### 02_Recherche

L'endpoint a ralenti en v2 et ses constats contiennent une contention avec l'endpoint 01_Shop_Catalogue, dont le verdict statistique est une régression. Donc, la cause probable est l'endpoint lui-même (REGRESSION_INDUITE). L'endpoint n'a pas été identifié comme un goulot d'étranglement et il n'y a aucune amélioration démontrée pour expliquer son ralentissement.

Chiffres cités : `20.9 %`

### 03_Fiche_Produit

L'endpoint a ralenti en v2 et ses constats contiennent une contention avec l'endpoint 01_Shop_Catalogue, dont le verdict statistique est une régression. Donc, la cause probable est due au propre code de cet endpoint (03_Fiche_Produit). Les autres endpoints ne sont pas impliqués dans cette conclusion.

Chiffres cités : `23.7 %`

### 04_Commande

L'endpoint a régressé (STABLE en v1, REGRESSION_PROBABLE en v2) et il n'y a pas de constat de contention avec un autre endpoint. De plus, les verdicts statistiques des autres endpoints indiquent une amélioration ou une regression, ce qui ne permet pas d'attribuer la régression à l'endpoint lui-même.

Chiffres cités : `3.28`

### 05_Rapport_Ventes

L'endpoint a régressé en v2 (p95 de 1541.2 ms vs 304.5 ms en v1) et ses constats contiennent une contention avec l'endpoint 01_Shop_Catalogue, dont le verdict statistique est une régression. Cependant, la preuve statistique pour cette régression induite n'est pas fiable (verdict NON_CONCLUANT). La cause racine est donc attribuée au code propre de cet endpoint.

Chiffres cités : `1541.2`, `304.5`

## Goulots d'étranglement principaux

- **01_Shop_Catalogue** : Contient une contention avec l'endpoint 02_Recherche, ce qui cause un ralentissement. La version v2 a également régressé.
- **03_Fiche_Produit** : Contient une contention avec l'endpoint 01_Shop_Catalogue et 02_Recherche, ce qui cause un ralentissement. La version v2 a également régressé.

## Recommandations

- [haute] **01_Shop_Catalogue** : Évaluer la cause racine de la contention entre les endpoints 01_Shop_Catalogue et 02_Recherche pour améliorer l'endpoint 01_Shop_Catalogue.
- [haute] **03_Fiche_Produit** : Évaluer la cause racine de la contention entre les endpoints 01_Shop_Catalogue et 03_Fiche_Produit pour améliorer l'endpoint 03_Fiche_Produit.
- [moyenne] **02_Recherche** : Évaluer la cause racine de la contention entre les endpoints 01_Shop_Catalogue et 02_Recherche pour améliorer l'endpoint 02_Recherche.

## Limites de l'analyse

- Le verdict NON_CONCLUANT pour le p95 de 05_Rapport_Ventes indique une incertitude sur la cause racine.
- Les verdicts PROBABLE et REGRESSION_INDUITE pour les endpoints 01_Shop_Catalogue, 02_Recherche, 03_Fiche_Produit et 04_Commande montrent des améliorations ou des régressions potentielles mais sans preuve statistique fiable.

---

Tokens en entrée : 9483 | tokens en sortie : 1480 | durée totale : 197.9 s