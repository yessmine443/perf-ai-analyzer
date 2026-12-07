# Journal de prompts

Ce journal trace chaque prompt envoyé à l'IA dans la chaîne : version, objectif, techniques de prompt engineering, réglages, résultat et décision.

- **Preuves brutes** : `reports/journal_prompts.jsonl` (une ligne par appel) et `reports/prompts/` (prompt système, prompt utilisateur et sortie de chaque appel, en texte intégral). Ces fichiers sont écrits automatiquement par `analyzer/ai_report.py`.
- **Règle de méthode** : une version de prompt est figée **avant** son évaluation. Toute modification crée une nouvelle version (`PROMPT_VERSION` dans `ai_report.py`), évaluée avec le même validateur (`validate_ai.py`) et la même grille (`docs/grille_attendue.json`).

## Récapitulatif des appels

| Date | Version | Modèle | Objectif | Durée | Tokens entrée / sortie | Score (validate_ai) | Fichiers |
|---|---|---|---|---|---|---|---|
| 2026-11-04 16:55 | v1 | qwen2.5:3b (Ollama, CPU) | Rapport complet v1 → v2 | 247,9 s | 3 642 / 1 283 | 8,5 / 13 (65,4 %) | `prompts/20261104-1655_v1_qwen2.5_3b_*` |
| 2026-11-11 01:10 | ia-seule-v1 | qwen2.5:3b (Ollama, CPU) | Détection sans verdicts statistiques | 358,5 s | 4 401 / 1 372 | 6 / 13 (46,2 %) | `prompts/*_ia-seule-v1_qwen2.5_3b_ia-seule_*` |
| 2026-11-16 | v1 (run2, run3) | qwen2.5:3b (Ollama, CPU) | Répétabilité du prompt v1 | 257 et 290 s | 3 642 / 1 283 et 1 514 | 8,5 et 10,5 / 13 | `prompts/20261116-*_v1_*_run2_*`, `_run3_*` |
| 2026-11-16 | ia-seule-v1 (run2, run3) | qwen2.5:3b (Ollama, CPU) | Répétabilité de l'IA seule | 273 et 371 s | 4 401 / 1 133 et 1 794 | 6 et 3,5 / 13 | `prompts/20261116-*_ia-seule-v1_*_run2_*`, `_run3_*` |
| 2026-11-16 | v2 (3 exécutions) | qwen2.5:3b (Ollama, CPU) | Un appel par endpoint + synthèse, procédure explicite | voir `journal_prompts.jsonl` | 6 appels par rapport | 9,5 / 13 les 3 fois | `prompts/*_v2-endpoint_*`, `prompts/*_v2-synthese_*` |

## Prompt v1 — Rapport de performance à partir des résultats calculés

**Objectif.** Faire rédiger un rapport synthétique (une conclusion par endpoint, goulots, recommandations, limites) à partir des résultats des étapes 3 à 5, déjà calculés par Python.

**Techniques de prompt engineering utilisées.**

| Technique | Mise en œuvre | Pourquoi |
|---|---|---|
| Rôle | « Tu es un ingénieur performance senior » | Oriente le vocabulaire et le niveau d'analyse |
| Règles numérotées | 7 règles strictes | Consignes explicites, faciles à vérifier une par une |
| Interdiction de calculer | Règle 1 : aucun chiffre inventé, aucun nouveau calcul | Les modèles de langage se trompent souvent en arithmétique |
| Citation obligatoire | Règle 2 : chaque conclusion cite un chiffre recopié exactement | Permet de détecter automatiquement les chiffres inventés |
| Définitions | Règle 3 : régression, régression induite, goulot, etc. | Vocabulaire commun avec la grille d'évaluation ; on définit des concepts, jamais les réponses |
| Expression de l'incertitude | Règle 5 | Éviter qu'un verdict « probable » soit présenté comme certain |
| Sortie structurée | Schéma JSON imposé par Ollama (`format`), valeurs fermées (`enum`) pour l'endpoint, la classification et la confiance | Sortie toujours analysable, évaluable automatiquement |
| Contexte compact | « Digest » de ~3 600 tokens au lieu des fichiers bruts | Un petit modèle se trompe moins avec peu de chiffres bien organisés |
| Explication des champs | Bloc `lecture_des_champs` dans le digest | Le modèle sait lire une p-valeur, un intervalle de confiance, une contention |
| Reproductibilité | Température 0,2, graine 42 | Deux appels donnent des résultats proches |

**Ce que le prompt ne contient jamais.** La vérité terrain (`docs/verite_terrain.md`) et la grille attendue : l'IA ne reçoit que des mesures.

**Prompt système** (texte intégral : `reports/prompts/20261104-1655_v1_qwen2.5_3b_systeme.txt`). Structure :

1. Rôle et contexte (résultats déjà calculés).
2. Règle 1 : n'utiliser que les chiffres fournis, aucun calcul.
3. Règle 2 : citer l'endpoint et un chiffre exact pour chaque conclusion.
4. Règle 3 : définitions des 7 classifications et du goulot.
5. Règle 4 : le verdict statistique peut être affiné, mais tout désaccord doit être justifié.
6. Règle 5 : exprimer l'incertitude.
7. Règle 6 : valeurs possibles de la cause racine.
8. Règle 7 : répondre uniquement en JSON conforme au schéma.

**Prompt utilisateur.** Le digest au format JSON (contexte du test, aide à la lecture des champs, puis pour chaque endpoint : verdict statistique, latence et erreurs v1 → v2, profil de chaque version, constats de goulots et de contention), suivi de la demande de rapport.

**Résultat et évaluation** (`reports/validation_auto_ollama_qwen2.5_3b.json`).

| Indicateur | Valeur |
|---|---|
| Score contre la grille | 8,5 / 13 (65,4 %) |
| Score sur l'analyse propre de l'IA (causes et goulots) | 4 / 8 |
| Classifications recopiées du verdict statistique | 5 / 5 (100 %) |
| Causes racines correctes | 1 / 5 |
| Chiffres inventés | 1 (« 68,9 % » ; valeur réelle 19,9 %) |
| Contradictions entre texte et classification | 10 |
| Goulot obligatoire oublié | `05_Rapport_Ventes` |

**Observations.**

- Le modèle a respecté le format (JSON valide du premier coup) mais pas le fond : il recopie les verdicts au lieu de les analyser.
- La règle 2 (citer des chiffres exacts) n'a pas empêché une invention, mais elle a permis de la **détecter automatiquement**.
- Les justifications reprennent la même phrase pour les 5 endpoints : le modèle ne traite pas chaque endpoint séparément.
- Les définitions de la règle 3 sont reprises dans le texte (« régression induite ») sans être appliquées à la classification.

**Décision.** Le prompt v1 reste figé et sert de référence. Pistes pour une v2 : traiter un endpoint par requête (contexte plus court, moins de copier-coller entre endpoints), et une expérience sans les verdicts statistiques pour mesurer la capacité de l'IA à détecter seule les régressions.

## Prompt ia-seule-v1 — Détection des régressions sans verdicts statistiques

**Objectif.** Mesurer si l'IA détecte les régressions par elle-même, comme le demande l'énoncé. Le prompt v1 ne permettait pas de le savoir : l'IA y recopiait les verdicts fournis.

**Ce qui change par rapport au prompt v1.**

| Élément | Prompt v1 | ia-seule-v1 |
|---|---|---|
| Verdict statistique, p-valeurs, IC95, delta de Cliff | Fournis | Retirés |
| Constats de goulots et de contention | Interprétés (« ralentit quand… ») | Chiffres bruts de contention, sans indication de significativité |
| Percentiles | p50, p90 (+ p95 dans le profil) | p50, p90, p95, p99 |
| Nombre de requêtes par version | Absent | Ajouté (`samples`), pour juger la fiabilité |
| Règle 4 | Affiner le verdict statistique en justifiant | Tenir compte de la fiabilité (petit écart, peu de mesures, percentile élevé d'un endpoint à pics) |

Le reste est identique : rôle, règles 1-2-3-5-6-7, schéma JSON, modèle, température 0,2, graine 42, même grille et même validateur.

**Prévisions écrites avant l'exécution.** Recherche et Shop détectés ; faux positif probable sur le rapport des ventes (p90 +266 %) ; cause de la fiche produit non trouvée ; incertitude de la commande mal exprimée.

**Résultat** (`reports/validation_auto_ollama_qwen2.5_3b_ia-seule.json`).

| Endpoint | Attendu | IA seule | Résultat |
|---|---|---|---|
| 01_Shop_Catalogue | AMELIORATION | AMELIORATION_PROBABLE | Acceptable |
| 02_Recherche | REGRESSION | REGRESSION_INDUITE, cause « propre code » | Fausse et contradictoire |
| 03_Fiche_Produit | REGRESSION_INDUITE | AMELIORATION_PROBABLE | Sens inverse |
| 04_Commande | REGRESSION_PROBABLE | AMELIORATION_PROBABLE | Sens inverse |
| 05_Rapport_Ventes | NON_CONCLUANT | STABLE | Acceptable |

Score 6 / 13 (46,2 %), dont 3 points dus à la cause « propre code » mise pour les 5 endpoints ; 0 chiffre inventé ; 1 contradiction détectée ; goulot hors SLA oublié.

**Observations.**

- Deux régressions réelles sur trois sont classées comme des améliorations : utilisée seule, l'IA aurait laissé passer la v2.
- La prévision de faux positif sur le rapport des ventes ne s'est pas confirmée.
- Le validateur automatique ne détecte pas une classification contraire aux chiffres (amélioration alors que le p90 augmente) : il compare la classification au texte, pas aux données.

**Décision.** La détection des régressions reste confiée aux statistiques. Prochaine étape : répéter les deux prompts pour mesurer la stabilité des réponses (même prompt, plusieurs exécutions).

## Prompt v2 — Un appel par endpoint et procédure explicite

**Objectif.** Corriger les erreurs du prompt v1 (texte copié d'un endpoint à l'autre, contradictions, cause racine uniforme, goulot oublié) en donnant au modèle un seul endpoint à la fois et des règles explicites.

**Ce qui change par rapport au prompt v1.**

| Élément | Prompt v1 | Prompt v2 |
|---|---|---|
| Structure | 1 appel pour les 5 endpoints (~3 600 tokens) | 5 appels courts (un par endpoint) + 1 appel de synthèse |
| Données d'un appel | Les 5 endpoints | Un endpoint + les verdicts statistiques des autres |
| Cause racine (règle 6) | Liste des valeurs possibles | Procédure en trois cas : contention avec un endpoint en régression → cet endpoint ; régression ou amélioration → « propre code » ; sinon → « aucune » |
| Goulot (règle 7) | Définition générale | Vrai seulement si les constats contiennent SLA_DEPASSE ou TEMPS_DOMINANT |
| Synthèse | Dans le même appel | Appel séparé : ne lister que les goulots marqués, recommandations concrètes |

**Biais déclaré.** La procédure a été rédigée en connaissant les erreurs du v1 et les réponses attendues : elle traduit en mots les règles que nos scripts Python appliquent déjà.

**Prévisions écrites avant l'exécution.** Causes et goulots nettement meilleurs, beaucoup moins de contradictions, accord avec les statistiques toujours à 100 %.

**Résultat (3 exécutions).** 9,5 / 13 (73,1 %) les trois fois ; 0 chiffre inventé ; 0, 2 et 2 contradictions ; goulot hors SLA oublié les trois fois.

| Étape du v2 | Règle | Respectée ? |
|---|---|---|
| Appels par endpoint | Cause racine en trois cas (règle 6) | Non : « propre code » pour les 5 endpoints |
| Appels par endpoint | Goulot si SLA_DEPASSE ou TEMPS_DOMINANT (règle 7) | Non : « faux » pour les 5 endpoints |
| Synthèse | Ne lister que les goulots marqués | Non : liste 02_Recherche et 03_Fiche_Produit, les deux endpoints en régression |

**Observations.**

- Le découpage rend le modèle stable (même score trois fois) et supprime le chiffre inventé : il améliore la forme.
- Le modèle n'applique pas des règles conditionnelles simples, alors que les données nécessaires sont sous ses yeux ; il remplit chaque champ avec une valeur unique.
- La synthèse confond régression et goulot, la distinction que le prompt définissait.
- Limite du validateur : il vérifie qu'aucun goulot obligatoire ne manque, mais ne pénalise pas un goulot listé à tort ; le score du v2 est donc légèrement surestimé.

**Décision.** Les règles de cause racine et de goulot restent appliquées par Python (`bottlenecks.py`, `regression.py`) ; l'IA est limitée à la rédaction, sous validation humaine.

## Prompt v3 — Raisonnement en étapes, données pré-jointes, exemples

**Objectif.** Faire appliquer par le modèle les règles de cause racine et de goulot, que la v2 ignorait.

**Diagnostic de la v2.** Pour choisir une cause, le modèle devait, en une seule fois, lire son verdict, trouver le nom d'un endpoint dans une phrase, chercher le verdict de cet endpoint ailleurs dans les données et combiner deux conditions. Il sautait ce raisonnement et mettait une valeur unique (« propre code »).

**Ce qui change par rapport à la v2.**

| Technique | Mise en œuvre |
|---|---|
| Raisonnement en étapes obligatoires | Le schéma JSON impose 4 champs avant la décision : verdict recopié, « est-ce une régression ? », endpoints en contention qui ont régressé, types de constats |
| Données pré-jointes | Python fournit chaque contention avec le verdict de l'endpoint responsable, et la liste des types de constats |
| Règles ordonnées | A, B, C : la première règle vraie l'emporte |
| Exemples (few-shot) | Trois exemples sur des endpoints fictifs, couvrant la régression induite, l'amélioration avec contention et le goulot sans régression |
| Synthèse | Python fournit la liste exacte des goulots marqués ; consigne « ni plus ni moins » |

**Biais déclaré.** Les exemples couvrent les cas où la v2 a échoué, et Python prépare une partie du travail : le modèle devient l'exécutant d'une procédure écrite par nous.

**Prévisions écrites avant l'exécution.** Causes et goulots corrects pour la plupart des endpoints, score nettement supérieur à 73 %, temps plus long.

**Résultat (3 exécutions).** 10 / 13 (76,9 %) les trois fois ; 0 chiffre inventé ; 0 contradiction ; goulot hors SLA listé 2 fois sur 3 ; environ 9 200 tokens en entrée par rapport (2,5 fois la v1).

| Endpoint | Décision (identique aux 3 exécutions) | Juste ? |
|---|---|---|
| 01_Shop_Catalogue | AMELIORATION, propre code | Oui (mais types de constats mal recopiés : SLA_DEPASSE au lieu de TEMPS_DOMINANT) |
| 02_Recherche | REGRESSION_INDUITE, cause 01_Shop_Catalogue | Non : le Shop, en amélioration, n'aurait pas dû passer le filtre de l'étape 3 |
| 03_Fiche_Produit | REGRESSION_INDUITE, cause 02_Recherche ; goulot vrai | Cause juste (première fois) ; goulot faux, avec une justification qui invente un constat SLA_DEPASSE |
| 04_Commande | REGRESSION_PROBABLE, propre code | Oui |
| 05_Rapport_Ventes | NON_CONCLUANT, aucune ; goulot vrai | Oui (première fois) |

**Observations.**

- Les règles A, B, C sont appliquées de façon cohérente avec les étapes écrites : le problème de la v2 est résolu.
- Les erreurs se déplacent vers les opérations les plus simples (recopier une liste, filtrer deux éléments) et elles sont systématiques.
- Une justification peut contredire les étapes que le modèle vient d'écrire (hallucination de raisonnement).
- Le champ chiffres_cites contient des noms de verdicts au lieu de chiffres ; le validateur ne le pénalise pas.
- La synthèse a omis une fois un goulot de la liste fournie, malgré la consigne « ni plus ni moins ».

**Décision.** La v3 est la meilleure version du prompt, mais les opérations où elle se trompe sont triviales en Python : les décisions (cause, goulot, classification) restent dans le code.

## Prompt v4 — Étapes atomiques (résultat négatif)

**Objectif.** Corriger les deux erreurs systématiques de la v3 : le filtrage des contentions de la recherche et le goulot de la fiche produit.

**Ce qui change par rapport à la v3.**

| Erreur de la v3 | Changement dans la v4 |
|---|---|
| Le Shop (en amélioration) passe le filtre de la recherche | Examen de chaque contention une par une : cause, verdict, cause_en_regression (vrai ou faux), puis liste construite |
| Goulot vrai sans SLA_DEPASSE | Deux questions oui/non avant le goulot : contient SLA_DEPASSE ? contient TEMPS_DOMINANT ? |
| Constats mal recopiés | Deux listes courtes (v1 et v2) au lieu d'une liste fusionnée |
| chiffres_cites contient des mots | Le schéma impose des nombres |
| Synthèse : goulot oublié une fois | Recopie obligatoire de la liste des goulots avant la rédaction |

**Prévisions écrites avant l'exécution.** Recherche et goulot de la fiche corrigés, score de 12 à 13 / 13. **Prévision fausse.**

**Résultat (3 exécutions).** 7,5 / 13 (57,7 %) les trois fois ; 0 chiffre inventé ; 0 contradiction ; goulot hors SLA listé 3 fois sur 3 ; environ 12 000 tokens en entrée et 6 à 8 minutes par rapport.

| Endpoint | Décision (identique aux 3 exécutions) | Juste ? |
|---|---|---|
| 01_Shop_Catalogue | REGRESSION_INDUITE, cause 02_Recherche | Non (nouvelle erreur) : étapes justes (etape2 faux), mais règle A appliquée quand même |
| 02_Recherche | REGRESSION_INDUITE, cause 01_Shop_Catalogue | Non : erreur de la v3 non corrigée |
| 03_Fiche_Produit | REGRESSION_INDUITE, cause 02_Recherche ; goulot faux | Oui (goulot corrigé) |
| 04_Commande | REGRESSION_PROBABLE, propre code | Oui |
| 05_Rapport_Ventes | STABLE, cause propre code ; goulot vrai | Non (nouvelle erreur) : etape1 juste (NON_CONCLUANT), mais règle C ignorée |

**Observations.**

- Erreur inverse de la v3 : les étapes intermédiaires sont justes, mais la décision finale ne les utilise plus.
- Un prompt plus long et plus détaillé surcharge le modèle de 3 milliards de paramètres : il ne garde plus toutes les conditions d'une règle en même temps.
- Seule amélioration nette : la recopie obligatoire de la liste des goulots dans la synthèse (goulot hors SLA listé 3 fois sur 3).
- Coût en hausse de 30 % par rapport à la v3, pour un score en baisse de 19 points.

**Décision.** La v3 reste la meilleure version. Les itérations sur le prompt sont arrêtées : au-delà de la v3, chaque ajout dégrade le résultat. Les décisions (cause, goulot, classification) restent appliquées par Python.

## Répétabilité (3 exécutions par prompt)

| Prompt | Score moyen | Minimum – maximum | Observation |
|---|---|---|---|
| v1 | 70,5 % | 65,4 – 80,8 % | Classifications toujours recopiées ; causes uniformes, mais différentes selon l'exécution |
| ia-seule-v1 | 39,8 % | 26,9 – 46,2 % | Trois rapports, trois conclusions différentes sur les mêmes données |
| v2 | 73,1 % | 73,1 – 73,1 % | Réponses stables |

Malgré une température de 0,2 et une graine fixe (42), les réponses varient : sur un processeur à 8 fils de calcul, de petites différences d'ordre des opérations suffisent à changer la suite du texte. Un prompt ne peut donc pas être jugé sur une seule exécution.

## Utilisation d'un assistant IA pendant le développement

Un assistant conversationnel (Claude, Anthropic) a été utilisé pour concevoir l'architecture, écrire le code des scripts et rédiger la documentation. Les choix de méthode (règles statistiques, grille attendue) ont été discutés, testés sur nos propres résultats et corrigés quand ils produisaient des erreurs (par exemple le faux positif de la première version de `regression.py`). Les décisions de validation humaine sont celles des étudiants.
