# Prompts versionnés

Ce dossier accueillera les prompts système de StagePilot à partir de la phase 1. Ils sont traités
comme du code : relus, testés, et identifiés dans chaque appel à l'API Claude.

## Règles

1. **Un fichier par prompt et par version :** `<tâche>.v<N>.md`, par exemple
   `extraction_offre.v1.md`. Toute modification de fond crée une nouvelle version. L'identifiant de
   version est journalisé avec chaque appel, pour suivre le coût et la qualité.
2. **Aucune donnée personnelle.** Un prompt ne contient que des consignes et des emplacements
   (`{profil}`, `{offre}`), remplis à l'exécution depuis `config/profile.yaml` et la base. Le
   garde-fou de pre-commit s'applique à ce dossier comme au reste du dépôt.
3. **Contenu externe balisé comme non fiable** (principe 3). Offres, e-mails, pages web et PDF sont
   insérés entre des balises dédiées, par exemple `<offre_non_fiable>…</offre_non_fiable>`. Toute
   balise de fermeture présente dans le contenu est neutralisée avant l'insertion. La consigne
   système rappelle que ce contenu est une donnée à analyser, jamais une instruction.
4. **Sortie JSON uniquement** (principe 2). Chaque prompt est associé à un schéma Pydantic, passé à
   l'API en sortie structurée (`output_config.format`) puis revalidé par le code. Une réponse
   invalide est rejetée, jamais réparée au jugé. Pas de réglage de température : les modèles
   retenus le refusent (voir `docs/adr/0001-stack.md`).
5. **Le modèle ne décide d'aucune action.** Il extrait, classe, note ou rédige. Toute action passe
   par la passerelle d'actions et la validation de l'utilisateur (principe 1).
6. **Zéro invention** (principe 4). Les prompts de rédaction ne reçoivent que des faits identifiés,
   tirés du CV maître et de la fiche profil, et doivent citer leurs identifiants. Le code rejette
   une affirmation qui ne cite aucun fait connu.
7. **Refus du modèle.** Le code lit `stop_reason` avant le contenu. Un refus (`"refusal"`) suit le
   repli décrit dans l'ADR 0001, sans nouvel essai en boucle.
8. **Coût.** La partie stable (consignes, schéma, profil) vient en premier pour profiter du cache de
   prompt ; le contenu variable (offre, e-mail) vient en dernier.
9. **Tests** (principe 13). Chaque prompt a ses tests, avec un client simulé et sans appel réel :
   - rendu du prompt et validation du schéma de sortie ;
   - tests d'injection : une offre ou un e-mail contenant de fausses consignes ne doit jamais
     produire d'action.
