# Rapport d'analyse de performance v1 → v2

> **Généré par IA** (ollama / `qwen2.5:3b`, mode `complet`, prompt `v1`) le 2026-11-16 16:26.
> **Statut : À VALIDER par les étudiants.** Les conclusions ci-dessous ne sont pas vérifiées.

## Résumé

Les tests de charge ont révélé que l'API e-commerce a subi des changements variables entre la version v1 et v2 pour différents endpoints. Certains ont amélioré, d'autres ont ralenti ou montré un comportement inquiétant.

## Conclusions par endpoint

| Endpoint | Classification IA | Verdict statistique | Goulot | Cause racine | Confiance |
|---|---|---|---|---|---|
| 01_Shop_Catalogue | AMELIORATION | AMELIORATION | non | propre code | faible |
| 02_Recherche | REGRESSION | REGRESSION | non | propre code | faible |
| 03_Fiche_Produit | REGRESSION | REGRESSION | non | propre code | faible |
| 04_Commande | REGRESSION_PROBABLE | REGRESSION_PROBABLE | non | propre code | faible |
| 05_Rapport_Ventes | NON_CONCLUANT | NON_CONCLUANT | oui | inconnue | faible |

⚠️ = l'IA s'écarte du verdict statistique : désaccord à examiner en priorité.

### 01_Shop_Catalogue

Les constats de contention indiquent que 02_Recherche est responsable des ralentissements observés, ce qui ne change pas la conclusion sur l'endpoint propre.

Chiffres cités : `delta_p50_pct -28.6`, `delta_p90_pct -11.6`

### 02_Recherche

Les constats de contention indiquent que 01_Shop_Catalogue est responsable des ralentissements observés, ce qui ne change pas la conclusion sur l'endpoint propre.

Chiffres cités : `delta_p50_pct 200.0`, `delta_p90_pct 233.3`

### 03_Fiche_Produit

Les constats de contention indiquent que 01_Shop_Catalogue et 02_Recherche sont responsables des ralentissements observés, ce qui ne change pas la conclusion sur l'endpoint propre.

Chiffres cités : `delta_p50_pct 12.5`, `delta_p90_pct 40.0`

### 04_Commande

Les constats de contention indiquent que 01_Shop_Catalogue et 02_Recherche sont responsables des ralentissements observés, ce qui ne change pas la conclusion sur l'endpoint propre.

Chiffres cités : `delta_p50_pct 5.1`, `delta_p90_pct 3.0`

### 05_Rapport_Ventes

Les constats de contention indiquent que 01_Shop_Catalogue et 02_Recherche sont responsables des ralentissements observés, ce qui ne change pas la conclusion sur l'endpoint propre.

Chiffres cités : `delta_p50_pct 0.5`, `delta_p90_pct 266.2`

## Goulots d'étranglement principaux

- **01_Shop_Catalogue** : Temps dominant de la réponse cumulé (32.1%) et contention avec 02_Recherche.
- **02_Recherche** : Temps dominant de la réponse cumulé (69.8%) et contention avec 01_Shop_Catalogue.

## Recommandations

- [haute] **02_Recherche** : Évaluer les ralentissements observés sur 02_Recherche en raison des constats de contention.
- [moyenne] **03_Fiche_Produit** : Évaluer la responsabilité d'autres endpoints pour les ralentissements observés sur 03_Fiche_Produit.
- [moyenne] **01_Shop_Catalogue, 02_Recherche** : Continuer à surveiller l'impact de la contention entre 01_Shop_Catalogue et 02_Recherche sur les performances globales.
- [moyenne] **01_Shop_Catalogue, 03_Fiche_Produit** : Évaluer l'impact de la contention entre 01_Shop_Catalogue et 03_Fiche_Produit sur les performances globales.
- [moyenne] **02_Recherche, 03_Fiche_Produit** : Continuer à surveiller l'impact de la contention entre 02_Recherche et 03_Fiche_Produit sur les performances globales.
- [moyenne] **01_Shop_Catalogue, 04_Commande** : Continuer à surveiller l'impact de la contention entre 01_Shop_Catalogue et 04_Commande sur les performances globales.
- [moyenne] **02_Recherche, 04_Commande** : Continuer à surveiller l'impact de la contention entre 02_Recherche et 04_Commande sur les performances globales.

## Limites de l'analyse

- Les conclusions sont basées uniquement sur les constats de contention. D'autres facteurs peuvent influencer les performances observées.
- La conclusion 'NON_CONCLUANT' pour l'endpoint 05_Rapport_Ventes est due à des variations significatives dans la réponse cumulée.
- Il n'est pas possible d'établir avec certitude si une régression induite ou une régression induite par un autre endpoint est en cause.

---

Tokens en entrée : 3642 | tokens en sortie : 1514 | durée totale : 290.3 s