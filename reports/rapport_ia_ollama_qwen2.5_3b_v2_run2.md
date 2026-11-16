# Rapport d'analyse de performance v1 → v2

> **Généré par IA** (ollama / `qwen2.5:3b`, mode `v2`, prompt `v2`) le 2026-11-16 17:02.
> **Statut : À VALIDER par les étudiants.** Les conclusions ci-dessous ne sont pas vérifiées.

## Résumé

La version v2 de l'API e-commerce a régressé sur les endpoints 01_Shop_Catalogue et 03_Fiche_Produit, avec des temps de latence élevés et des taux d'erreurs significatifs. Les constats indiquent une contention entre ces deux endpoints, mais la cause exacte n'est pas clairement établie. La version v2 doit être livrée avec les améliorations notées sur 01_Shop_Catalogue et le maintien des performances sur 03_Fiche_Produit.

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

- **01_Shop_Catalogue** : Contient une contention avec l'endpoint 02_Recherche, ce qui ralentit son temps de latence et augmente ses taux d'erreurs.
- **03_Fiche_Produit** : Contient une contention avec l'endpoint 01_Shop_Catalogue, ce qui ralentit son temps de latence et augmente ses taux d'erreurs. Il est également sujet à des comportements irréguliers.

## Recommandations

- [haute] **01_Shop_Catalogue** : Étudier les causes profondes du ralentissement de l'endpoint 01_Shop_Catalogue et identifier une solution pour améliorer ses performances.
- [moyenne] **03_Fiche_Produit** : Évaluer les comportements irréguliers de l'endpoint 03_Fiche_Produit et identifier une solution pour améliorer ses performances.
- [basse] ***** : Continuer à surveiller les autres endpoints pour détecter d'éventuelles régressions ou problèmes similaires.

## Limites de l'analyse

- Les verdicts statistiques sur la cause racine de l'amélioration de l'endpoint 01_Shop_Catalogue et du ralentissement de l'endpoint 03_Fiche_Produit sont faibles, ce qui rend difficile d'établir une conclusion définitive.
- Il est possible que les comportements irréguliers observés sur l'endpoint 03_Fiche_Produit soient dus à des fluctuations temporaires et non à un problème de code propre.

---

Tokens en entrée : 9483 | tokens en sortie : 1485 | durée totale : 218.1 s