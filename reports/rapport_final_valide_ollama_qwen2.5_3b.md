# Rapport de performance v1 → v2 — version validée

> Brouillon rédigé par IA (ollama / qwen2.5:3b), **validé par : yessmine , maissa** le 2026-11-11 00:06.

## Bilan de la validation

- Conclusions par endpoint : **0 validées**, **5 corrigées** sur 5
- Goulots : 0 validés, 1 corrigés, 1 rejetés, 1 ajoutés
- Recommandations : 0 validées, 2 corrigées, 1 rejetées, 3 ajoutées
- Contrôle automatique du brouillon : score 8.5 / 13 (65.4 %), 1 chiffre(s) inventé(s), 10 contradiction(s), taux de recopie des verdicts statistiques 100.0 %

## Résumé

La v2 améliore le catalogue (médiane -28,6 %) mais introduit deux régressions : la recherche est trois fois plus lente (médiane de 7 à 21 ms) et les commandes produisent plus d'erreurs (1,01 % à 3,28 %, preuve faible). La fiche produit ralentit aussi (p90 +40 %), sans changement de son code, à cause de la contention CPU avec la recherche. Le rapport des ventes reste le principal goulot, hors SLA dans les deux versions. Recommandation : ne pas livrer la v2 en l'état.

## Conclusions par endpoint

| Endpoint | Classification | Goulot | Cause racine | Statut |
|---|---|---|---|---|
| 01_Shop_Catalogue | AMELIORATION | non | propre code | ✏️ corrigée |
| 02_Recherche | REGRESSION | non | propre code | ✏️ corrigée |
| 03_Fiche_Produit | REGRESSION_INDUITE | non | 02_Recherche | ✏️ corrigée |
| 04_Commande | REGRESSION_PROBABLE | non | propre code | ✏️ corrigée |
| 05_Rapport_Ventes | NON_CONCLUANT | oui | aucune | ✏️ corrigée |

### 01_Shop_Catalogue — ✏️ corrigée

Régression forte due au code de la recherche : médiane de 7 à 21 ms (+200 %), p90 de 12 à 40 ms, IC95 du p90 [185,7 ; 263,6], delta de Cliff 0,962 (presque toutes les requêtes ralentissent). En v2, elle devient la principale source de contention CPU pour la fiche produit et le Shop.

> **Conclusion initiale de l'IA :** AMELIORATION, cause « aucune ». Les constats de contention indiquent que 02_Recherche est responsable du ralentissement, ce qui justifie la régression induite. Les temps de latence ont diminué significativement.
>
> **Motif de la correction :** Cause « aucune » incorrecte : l'amélioration vient du code de l'endpoint. La justification de l'IA parlait d'un ralentissement et d'une régression induite, en contradiction avec sa propre classification.

### 02_Recherche — ✏️ corrigée

Régression forte due au code de la recherche : médiane de 7 à 21 ms (+200 %), p90 de 12 à 40 ms, IC95 du p90 [185,7 ; 263,6], delta de Cliff 0,962 (presque toutes les requêtes ralentissent). En v2, elle devient la principale source de contention CPU pour la fiche produit et le Shop.

> **Conclusion initiale de l'IA :** REGRESSION, cause « aucune ». Les constats de contention indiquent que 01_Shop_Catalogue est responsable du ralentissement, ce qui justifie la régression induite. Les temps de latence ont augmenté significativement.
>
> **Motif de la correction :** Cause « aucune » incorrecte. L'IA attribuait le ralentissement au Shop par contention ; cette contention n'apparaît qu'en v2 et ne peut pas expliquer un triplement du temps de réponse.

### 03_Fiche_Produit — ✏️ corrigée

Régression induite : le code de la fiche n'a pas changé, mais son p90 passe de 15 à 21 ms (+40 %, IC95 [25,0 ; 53,3]). Les fiches démarrées pendant une recherche passent de 6,2 % à 21,5 %, avec une médiane de 8 à 18 ms (x2,25) dans ce cas.

> **Conclusion initiale de l'IA :** REGRESSION, cause « aucune ». Les constats de contention indiquent que 01_Shop_Catalogue et 02_Recherche sont responsables du ralentissement, ce qui justifie la régression induite. Les temps de latence ont augmenté significativement.
>
> **Motif de la correction :** Classification REGRESSION et cause « aucune » incorrectes : les constats de contention montrent que la cause est la régression de 02_Recherche, pas le code de la fiche.

### 04_Commande — ✏️ corrigée

Régression probable des erreurs : 4 erreurs sur 396 (1,01 %) en v1 contre 13 sur 396 (3,28 %) en v2, test de Fisher p = 0,047. La preuve reste faible avec 396 commandes et doit être confirmée par un test plus long. La latence est stable (médiane +5,1 %).

> **Conclusion initiale de l'IA :** REGRESSION_PROBABLE, cause « aucune ». Les constats de contention indiquent que 01_Shop_Catalogue et 02_Recherche sont responsables du ralentissement, ce qui justifie la régression induite. Les taux d'erreurs ont augmenté significativement.
>
> **Motif de la correction :** Cause « aucune » incorrecte et justification fausse : l'IA évoquait une contention avec le Shop et la recherche, absente des données pour cet endpoint. La régression porte sur les erreurs, pas sur la latence.

### 05_Rapport_Ventes — ✏️ corrigée

Aucune régression démontrée : médiane stable (303 à 304,5 ms), IC95 du p90 [-48,6 ; 373,1] trop large pour conclure, écart dû à la proportion de pics (6,5 % puis 10,7 %). C'est un goulot permanent : p95 de 1263 ms en v1 et 1541 ms en v2, au-dessus du SLA de 500 ms.

> **Conclusion initiale de l'IA :** NON_CONCLUANT, cause « aucune ». Les constats de contention indiquent que 01_Shop_Catalogue et 02_Recherche sont responsables du ralentissement, ce qui justifie la régression induite. Les taux d'erreurs ont augmenté significativement.
>
> **Motif de la correction :** Classification correcte mais justification fausse : l'IA affirmait une hausse des erreurs alors qu'il y a 0 erreur dans les deux versions, et une contention qui n'existe pas pour cet endpoint.

## Goulots d'étranglement

- **01_Shop_Catalogue** : 32,1 % du temps de réponse cumulé en v1 (réponse de 100 Ko, 500 produits par appel) et source de contention CPU pour la fiche produit. Aucun pic constaté. — ✏️ corrigée _(validateur : L'IA lui attribuait des pics (PICS) : 0 % de pics dans les données.)_
- **05_Rapport_Ventes** : Seul endpoint hors SLA : p95 de 1263 ms (v1) et 1541 ms (v2) pour un objectif de 500 ms, environ 30 % du temps cumulé, pics sur 6,5 à 10,7 % des requêtes. Il attend sans calculer et ne ralentit pas les autres endpoints. — ➕ ajoutée

## Recommandations

- [moyenne] **01_Shop_Catalogue** : Paginer le catalogue côté serveur (12 produits par page au lieu de 500) et mettre en cache la réponse JSON, pour réduire la taille des réponses et la contention CPU. — ✏️ corrigée
- [haute] **04_Commande** : Analyser les erreurs 500 de la v2 (accès à la base de données) et confirmer la régression par un test de 10 minutes avant de livrer. — ✏️ corrigée
- [haute] **02_Recherche** : Revenir à l'ancien algorithme de recherche, ou l'optimiser, avant de livrer la v2. — ➕ ajoutée
- [haute] **05_Rapport_Ventes** : Rendre le rapport asynchrone ou le mettre en cache pour respecter le SLA de 500 ms. — ➕ ajoutée
- [moyenne] **API (tous)** : Lancer plusieurs processus (uvicorn --workers 4) pour supprimer la contention CPU, puis vérifier par un nouveau test. — ➕ ajoutée

## Annexe : propositions de l'IA rejetées

- « Temps de réponse cumulé élevé (68.9%) et comportement irrégulier (PICS) lorsqu'elle est en contention avec d'autres endpoints. » — motif : Chiffre inventé : 68,9 % n'existe pas dans les données (valeur réelle 19,9 % en v2) ; aucun pic constaté. Son rôle de cause de contention est déjà décrit dans sa conclusion.
- « Élimination du comportement irrégulier (PICS) sur les endpoints 01_Shop_Catalogue et 02_Recherche » — motif : Fondée sur des pics inexistants : le Shop et la recherche n'ont pas de pics dans les données.
