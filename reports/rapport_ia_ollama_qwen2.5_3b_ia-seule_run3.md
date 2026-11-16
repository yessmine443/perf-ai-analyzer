# Rapport d'analyse de performance v1 → v2

> **Généré par IA** (ollama / `qwen2.5:3b`, mode `ia-seule`, prompt `ia-seule-v1`) le 2026-11-16 16:37.
> **Statut : À VALIDER par les étudiants.** Les conclusions ci-dessous ne sont pas vérifiées.

## Résumé

Les tests de charge montrent que l'application a subi quelques changements significatifs dans ses performances après la mise en place de la version v2. Certains endpoints ont régressé, tandis que d'autres ont amélioré ou restent stables.

## Conclusions par endpoint

| Endpoint | Classification IA | Verdict statistique | Goulot | Cause racine | Confiance |
|---|---|---|---|---|---|
| 01_Shop_Catalogue | REGRESSION_INDUITE ⚠️ | AMELIORATION | non | 02_Recherche | faible |
| 02_Recherche | REGRESSION_INDUITE ⚠️ | REGRESSION | non | 01_Shop_Catalogue | faible |
| 03_Fiche_Produit | REGRESSION_INDUITE ⚠️ | REGRESSION | non | 01_Shop_Catalogue | faible |
| 04_Commande | REGRESSION_INDUITE ⚠️ | REGRESSION_PROBABLE | non | 01_Shop_Catalogue | faible |
| 05_Rapport_Ventes | STABLE ⚠️ | NON_CONCLUANT | non |  | faible |

⚠️ = l'IA s'écarte du verdict statistique : désaccord à examiner en priorité.

### 01_Shop_Catalogue

La régression de l'01_Shop_Catalogue est probablement induite par la hausse du temps partage et des pics de latence dans 02_Recherche. Le rapport V2 montre une augmentation significative du temps partagé (de 32,1% à 21,7%) et un pic de 48ms pour l'01_Shop_Catalogue en comparaison avec 25ms pour la version précédente. Les pics sont également plus élevés dans le rapport V2.

Chiffres cités : `32.1`, `21.7`, `48`

### 02_Recherche

La régression de l'02_Recherche est probablement induite par la hausse du temps partagé et des pics de latence dans 01_Shop_Catalogue. Le rapport V2 montre une augmentation significative du temps partagé (de 7,1% à 19,9%) et un pic de 68ms pour l'02_Recherche en comparaison avec 29,8ms pour la version précédente. Les pics sont également plus élevés dans le rapport V2.

Chiffres cités : `7.1`, `19.9`, `68`

### 03_Fiche_Produit

La régression de l'03_Fiche_Produit est probablement induite par la hausse du temps partagé et des pics de latence dans 01_Shop_Catalogue. Le rapport V2 montre une augmentation significative du temps partagé (de 8,6% à 9,1%) et un pic de 36ms pour l'03_Fiche_Produit en comparaison avec 28ms pour la version précédente. Les pics sont également plus élevés dans le rapport V2.

Chiffres cités : `8.6`, `9.1`, `36`

### 04_Commande

La régression de l'04_Commande est probablement induite par la hausse du temps partagé et des pics de latence dans 01_Shop_Catalogue. Le rapport V2 montre une augmentation significative du temps partagé (de 8,6% à 9,1%) et un pic de 36ms pour l'04_Commande en comparaison avec 28ms pour la version précédente. Les pics sont également plus élevés dans le rapport V2.

Chiffres cités : `8.6`, `9.1`, `36`

### 05_Rapport_Ventes

Les performances de l'05_Rapport_Ventes restent stables entre les deux versions, sans aucune régression ou amélioration notée.

Chiffres cités : 

## Goulots d'étranglement principaux

- **01_Shop_Catalogue** : L'01_Shop_Catalogue est responsable de la régression induite des autres endpoints, notamment 02_Recherche et 03_Fiche_Produit. Il a également un taux d'erreurs élevé (4% en v2) qui pourrait être lié à son comportement inconstant.
- **02_Recherche** : L'02_Recherche est responsable de la régression induite des autres endpoints, notamment 01_Shop_Catalogue et 03_Fiche_Produit. Il a également un taux d'erreurs élevé (4% en v2) qui pourrait être lié à son comportement inconstant.
- **03_Fiche_Produit** : L'03_Fiche_Produit est responsable de la régression induite des autres endpoints, notamment 01_Shop_Catalogue et 02_Recherche. Il a également un taux d'erreurs élevé (4% en v2) qui pourrait être lié à son comportement inconstant.
- **04_Commande** : L'04_Commande est responsable de la régression induite des autres endpoints, notamment 01_Shop_Catalogue et 02_Recherche. Il a également un taux d'erreurs élevé (4% en v2) qui pourrait être lié à son comportement inconstant.

## Recommandations

- [haute] **01_Shop_Catalogue, 02_Recherche, 03_Fiche_Produit, 04_Commande** : Évaluer les performances de l'01_Shop_Catalogue et des autres endpoints dépendants
- [moyenne] **01_Shop_Catalogue** : Analyser les pics de latence et de temps partagé dans l'01_Shop_Catalogue
- [moyenne] **02_Recherche, 03_Fiche_Produit, 04_Commande** : Évaluer la fiabilité des endpoints dépendants (02_Recherche, 03_Fiche_Produit, 04_Commande)
- [basse] **05_Rapport_Ventes** : Évaluer la fiabilité de l'05_Rapport_Ventes

## Limites de l'analyse

- Les conclusions sont basées sur des changements significatifs observés entre les versions v1 et v2, mais sans un test statistique pour confirmer la régression ou l'amélioration.
- La classification de 'REGRESSION_INDUITE' est faiblement fondée car elle repose uniquement sur une augmentation du temps partagé et des pics de latence. Il n'y a pas de preuve statistiquement significative d'une amélioration ou d'une pire performance.
- Les conclusions peuvent être influencées par la variabilité des mesures pour certains endpoints, notamment l'05_Rapport_Ventes qui est très variable.

---

Tokens en entrée : 4401 | tokens en sortie : 1794 | durée totale : 371.0 s