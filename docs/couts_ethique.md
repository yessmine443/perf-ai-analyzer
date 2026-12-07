# Coûts et éthique de l'IA dans la chaîne d'analyse de performance

## 1. Les coûts

L'IA coûte peu à générer, mais beaucoup à vérifier.

| Coût | Valeur mesurée | Source |
|---|---|---|
| Argent | 0 € : modèle local (Ollama, Qwen 2.5 3B). L'offre gratuite de Gemini a été refusée pour notre projet, la version payante exigeait une carte bancaire | Mise en place |
| Temps machine par rapport | 4 à 6 min (prompts v1 à v3), environ 7 min (prompt v4), sur 8 cœurs | `reports/journal_prompts.jsonl` |
| Taille des échanges par rapport | ~3 600 tokens en entrée (v1), ~9 500 (v2), ~9 200 (v3), ~12 000 (v4) : le découpage en plusieurs appels répète le contexte | `reports/journal_prompts.jsonl` |
| Total des expériences | 65 appels, 79,5 min de calcul, 123 704 tokens en entrée et 26 008 en sortie (5 versions de prompt, 3 exécutions chacune) | `reports/journal_prompts.jsonl` |
| Matériel | 2 à 5 Go de RAM ; le modèle 7B n'a pas pu être testé (stockage et mémoire insuffisants sur la VM) | Mise en place |
| Mise au point | Plusieurs heures : choix du modèle, carte graphique virtuelle à contourner (×13 en vitesse de lecture une fois le CPU forcé), 5 versions de prompt, validateur | Journal de prompts |
| Validation humaine | 6 min 24 s pour un rapport, avec une fiche de relecture préparée ; 5 conclusions sur 5 corrigées | `reports/validation_humaine_*.json` |
| Statistiques (référence) | Quelques secondes, 5 verdicts sur 5 corrects sur notre jeu de test, sans modèle | `analyzer/regression.py` |

**Le rendement du prompt engineering diminue.** De la v1 à la v3, le score passe de 70,5 % à 76,9 % pour 2,5 fois plus de tokens. La v4 consomme encore 30 % de plus et tombe à 57,7 %.

**Le gain réel porte sur la forme, pas sur l'analyse.** Le brouillon fournit une structure et des phrases, mais toutes les conclusions ont dû être revérifiées et corrigées : le travail d'analyse est refait par l'humain.

## 2. L'éthique

### 2.1 Le risque de confiance excessive

Le brouillon v1 présente un tableau qui semble juste, mais contient un chiffre inventé et dix contradictions. Dans l'expérience « IA seule », deux régressions réelles sur trois sont classées comme des améliorations. En v3 et v4, des justifications citent des constats qui n'existent pas. Ces erreurs sont écrites avec assurance.

**Mesure prise :** l'IA ne décide jamais. Son rapport est marqué « brouillon à valider », et le portail CI décide sur un verdict statistique.

### 2.2 La responsabilité

Un modèle ne peut pas être tenu responsable d'une version défectueuse livrée.

**Mesure prise :** chaque correction humaine est signée (nom du validateur) et justifiée (motif obligatoire, conservé à côté de la proposition initiale de l'IA). Les règles de décision sont explicites, versionnées et testées (25 tests pytest).

### 2.3 La confidentialité des données

L'offre gratuite de Gemini utilise les données envoyées pour améliorer les produits de Google. Pour les métriques d'une application de test, c'est acceptable ; pour les données de performance d'une entreprise, ça ne l'est pas.

**Mesure prise :** modèle local, aucune donnée ne quitte la machine. La CI n'a besoin d'aucun secret, et Kiwi TCMS n'est pas exposé sur Internet.

### 2.4 La transparence et la traçabilité

**Mesures prises :** journal de prompts automatique (chaque appel, chaque prompt, chaque sortie), prévisions écrites avant chaque expérience, résultats négatifs conservés (v4), et déclaration de l'assistant IA utilisé pendant le développement.

### 2.5 L'impact environnemental

Chaque rapport mobilise 8 cœurs pendant 4 à 8 minutes. Les répétitions et les versions successives multiplient cette consommation.

**Mesure prise :** l'IA est limitée à la rédaction, et la détection est confiée aux statistiques, qui coûtent quelques secondes. Le workflow CI n'est pas relancé pour les changements de documentation, et le rapport IA n'y est généré que sur demande.

### 2.6 Le respect des licences

Le frontend Orebi est réutilisé et adapté ; il est cité dans le README et dans le rapport.

## 3. Conclusion

L'IA coûte peu à générer mais beaucoup à vérifier. Utilisée seule, elle aurait pu faire livrer une version défectueuse. Notre chaîne la cantonne à la rédaction, sous validation humaine tracée, avec un modèle local qui protège les données, et confie les décisions à des règles statistiques explicites.
