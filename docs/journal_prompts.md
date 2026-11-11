# Journal de prompts

Ce journal trace chaque prompt envoyé à l'IA dans la chaîne : version, objectif, techniques de prompt engineering, réglages, résultat et décision.

- **Preuves brutes** : `reports/journal_prompts.jsonl` (une ligne par appel) et `reports/prompts/` (prompt système, prompt utilisateur et sortie de chaque appel, en texte intégral). Ces fichiers sont écrits automatiquement par `analyzer/ai_report.py`.
- **Règle de méthode** : une version de prompt est figée **avant** son évaluation. Toute modification crée une nouvelle version (`PROMPT_VERSION` dans `ai_report.py`), évaluée avec le même validateur (`validate_ai.py`) et la même grille (`docs/grille_attendue.json`).

## Récapitulatif des appels

| Date | Version | Modèle | Objectif | Durée | Tokens entrée / sortie | Score (validate_ai) | Fichiers |
|---|---|---|---|---|---|---|---|
| 2026-11-04 16:55 | v1 | qwen2.5:3b (Ollama, CPU) | Rapport complet v1 → v2 | 247,9 s | 3 642 / 1 283 | 8,5 / 13 (65,4 %) | `prompts/20261104-1655_v1_qwen2.5_3b_*` |
| 2026-11-11 01:10 | ia-seule-v1 | qwen2.5:3b (Ollama, CPU) | Détection sans verdicts statistiques | 358,5 s | 4 401 / 1 372 | 6 / 13 (46,2 %) | `prompts/*_ia-seule-v1_qwen2.5_3b_ia-seule_*` |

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

## Utilisation d'un assistant IA pendant le développement

Un assistant conversationnel (Claude, Anthropic) a été utilisé pour concevoir l'architecture, écrire le code des scripts et rédiger la documentation. Les choix de méthode (règles statistiques, grille attendue) ont été discutés, testés sur nos propres résultats et corrigés quand ils produisaient des erreurs (par exemple le faux positif de la première version de `regression.py`). Les décisions de validation humaine sont celles des étudiants.
