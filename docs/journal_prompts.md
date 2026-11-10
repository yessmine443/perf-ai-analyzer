# Journal de prompts

Ce journal trace chaque prompt envoyé à l'IA dans la chaîne : version, objectif, techniques de prompt engineering, réglages, résultat et décision.

- **Preuves brutes** : `reports/journal_prompts.jsonl` (une ligne par appel) et `reports/prompts/` (prompt système, prompt utilisateur et sortie de chaque appel, en texte intégral). Ces fichiers sont écrits automatiquement par `analyzer/ai_report.py`.
- **Règle de méthode** : une version de prompt est figée **avant** son évaluation. Toute modification crée une nouvelle version (`PROMPT_VERSION` dans `ai_report.py`), évaluée avec le même validateur (`validate_ai.py`) et la même grille (`docs/grille_attendue.json`).

## Récapitulatif des appels

| Date | Version | Modèle | Objectif | Durée | Tokens entrée / sortie | Score (validate_ai) | Fichiers |
|---|---|---|---|---|---|---|---|
| 2026-11-04 16:55 | v1 | qwen2.5:3b (Ollama, CPU) | Rapport complet v1 → v2 | 247,9 s | 3 642 / 1 283 | 8,5 / 13 (65,4 %) | `prompts/20261104-1655_v1_qwen2.5_3b_*` |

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

## Utilisation d'un assistant IA pendant le développement

Un assistant conversationnel (Claude, Anthropic) a été utilisé pour concevoir l'architecture, écrire le code des scripts et rédiger la documentation. Les choix de méthode (règles statistiques, grille attendue) ont été discutés, testés sur nos propres résultats et corrigés quand ils produisaient des erreurs (par exemple le faux positif de la première version de `regression.py`). Les décisions de validation humaine sont celles des étudiants.
