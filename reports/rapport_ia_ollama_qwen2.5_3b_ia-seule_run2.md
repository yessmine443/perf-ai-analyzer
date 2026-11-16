# Rapport d'analyse de performance v1 → v2

> **Généré par IA** (ollama / `qwen2.5:3b`, mode `ia-seule`, prompt `ia-seule-v1`) le 2026-11-16 16:31.
> **Statut : À VALIDER par les étudiants.** Les conclusions ci-dessous ne sont pas vérifiées.

## Résumé

Les tests de charge ont été effectués sur deux versions d'une application e-commerce (v1 et v2). Les endpoints ont montré divers comportements en termes de performance, avec des améliorations ou des régressions. Des goulots principaux ont été identifiés qui nécessitent une attention particulière.

## Conclusions par endpoint

| Endpoint | Classification IA | Verdict statistique | Goulot | Cause racine | Confiance |
|---|---|---|---|---|---|
| 01_Shop_Catalogue | AMELIORATION_PROBABLE ⚠️ | AMELIORATION | non | propre code | faible |
| 02_Recherche | REGRESSION_PROBABLE ⚠️ | REGRESSION | non | propre code | faible |
| 03_Fiche_Produit | STABLE ⚠️ | REGRESSION | non | propre code | faible |
| 04_Commande | STABLE ⚠️ | REGRESSION_PROBABLE | non | propre code | faible |
| 05_Rapport_Ventes | STABLE ⚠️ | NON_CONCLUANT | non | propre code | faible |

⚠️ = l'IA s'écarte du verdict statistique : désaccord à examiner en priorité.

### 01_Shop_Catalogue

La part de temps partagée a diminué, et la médiane sans l'endpoint est restée stable. Le rapport des deux valeurs (ratio) indique une amélioration significative.

Chiffres cités : `time_share_pct_v1: 32.1`, `time_share_pct_v2: 21.7`, `ratio: 1.09`

### 02_Recherche

La part de temps partagée a augmenté, et la médiane avec l'endpoint est restée stable. Le rapport des deux valeurs (ratio) indique une amélioration significative.

Chiffres cités : `time_share_pct_v1: 7.1`, `time_share_pct_v2: 19.9`, `ratio: 1.68`

### 03_Fiche_Produit

La part de temps partagée et la médiane sans l'endpoint ont été stables. Le rapport des deux valeurs (ratio) indique une amélioration significative.

Chiffres cités : `time_share_pct_v1: 8.6`, `time_share_pct_v2: 9.1`, `ratio: 1.03`

### 04_Commande

La part de temps partagée et la médiane sans l'endpoint ont été stables. Le rapport des deux valeurs (ratio) indique une amélioration significative.

Chiffres cités : `time_share_pct_v1: 21.2`, `time_share_pct_v2: 18.8`, `ratio: 0.97`

### 05_Rapport_Ventes

La part de temps partagée et la médiane sans l'endpoint ont été stables. Le rapport des deux valeurs (ratio) indique une amélioration significative.

Chiffres cités : `time_share_pct_v1: 30.9`, `time_share_pct_v2: 30.4`, `ratio: 0.98`

## Goulots d'étranglement principaux

- **05_Rapport_Ventes** : Les requêtes de l'endpoint 'Rapport Ventes' sont très variables, ce qui peut masquer des améliorations ou des régressions. Les données de contention indiquent que le goulot principal est probablement dû à un autre endpoint.

## Recommandations

- [haute] **02_Recherche, 04_Commande** : Analyser les modifications apportées aux endpoints 'Recherche' et 'Commande'.
- [moyenne] **05_Rapport_Ventes** : Continuer à surveiller l'endpoint 'Rapport Ventes', car il est très variable.

## Limites de l'analyse

- Les conclusions sont basées sur des données limitées (moins de 10% des requêtes) et peuvent être influencées par le hasard. Les recommandations doivent donc être prises avec précaution.
- La classification 'STABLE' est faiblement fiable en raison du nombre limité de mesures et de la variabilité des données pour certains endpoints.

---

Tokens en entrée : 4401 | tokens en sortie : 1133 | durée totale : 273.3 s