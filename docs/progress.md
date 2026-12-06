# Avancement

## Phase 0 : fondations

**État :** terminée. Point de contrôle franchi le 2026-12-07 : dépôt public créé et poussé, CI
verte.

### Livrables

| Livrable (`docs/SPEC.md`, section 9) | Réalisation |
|---|---|
| Questions bloquantes, en une seule liste | posées avant le plan, toutes répondues |
| ADR de la stack et arborescence | `docs/adr/0001-stack.md` ; arborescence dans `CLAUDE.md` |
| `CLAUDE.md` | règles de travail, principes de la section 3, conventions, commandes, épinglage |
| `docs/SPEC.md` | cahier des charges sans données personnelles, avec notes de vérification datées |
| `.gitignore`, pre-commit, CI | `.gitignore`, `.pre-commit-config.yaml`, `.github/workflows/ci.yml`, `.github/dependabot.yml` |
| `Makefile` | `make check`, `make test`, `make run`, plus `install`, `doctor`, `audit` et `format` |
| Docker Compose, `.env.example`, profil fictif | `Dockerfile`, `compose.yaml`, `.env.example`, `config/profile.example.yaml` |
| En plus | garde-fou des données personnelles, `stagepilot doctor`, `.claude/settings.json`, `docs/securite.md`, `prompts/README.md` |

### Critères de fin de phase

- **`make check` passe en local :** 20 contrôles pre-commit, 91 tests, couverture de 100 %.
- **`make check` en CI :** vérifié le 2026-12-07. Les trois jobs passent (`make check` avec les
  audits en ligne de zizmor, `pip-audit`, `Docker image` avec le test de fumée). Le premier passage
  avait échoué : setup-uv ne connaissait pas l'empreinte d'uv 0.13.13, désormais fournie dans le
  workflow.
- **gitleaks ne signale rien :** analyse de tout l'historique Git, à chaque `make check`.
- **Aucune donnée personnelle versionnée :** le garde-fou contrôle chaque fichier et chaque message
  de commit à partir du profil réel. Une recherche complémentaire dans l'index ne trouve le nom de
  l'auteur que dans `LICENSE` et `pyproject.toml`, où il est autorisé.

### Démo

| Commande | Résultat attendu |
|---|---|
| `make check` | 20 contrôles « Passed », puis `91 passed` et une couverture de 100 % |
| `uv run stagepilot doctor` | Python 3.14, DRY_RUN activé, profil présent ; chaque clé est « manquant » avec la phase qui en aura besoin, et aucune valeur n'est affichée |
| `git check-ignore -v --no-index .env config/profile.yaml data/stagepilot.db token.json PROMPT_StagePilot.md` | chaque chemin est ignoré, avec la ligne de `.gitignore` qui l'exclut |
| `uv run pre-commit run forbidden-files --files config/profile.yaml .env.example` | échec sur `config/profile.yaml` seulement : le fichier est refusé même ajouté avec `git add -f` |
| `uv run python scripts/check_personal_data.py --profile config/profile.example.yaml config/profile.example.yaml README.md` | avec le profil fictif comme référence : 12 signalements dans le fichier d'exemple (ligne et type de donnée, jamais la valeur), rien dans `README.md`, code de sortie 1 |

### Revue de sécurité

Points vérifiés :

- secrets et données personnelles hors de Git : `.gitignore`, `forbidden-files`, garde-fou,
  gitleaks, tests d'hygiène ;
- chaîne d'approvisionnement : `uv.lock` avec hachages, `--locked` partout, actions, hooks et images
  épinglés, zizmor sans constat (modes normal et pédantique), Dependabot avec un délai de 7 jours ;
- CI : aucune permission par défaut, lecture seule par job, pas d'identifiants laissés par le
  checkout, aucun `pull_request_target` ;
- conteneur : utilisateur sans privilèges, code non modifiable par le service, système de fichiers
  en lecture seule, aucune capacité, `no-new-privileges`, contexte de construction en liste
  blanche (`.dockerignore`) ;
- configuration : secrets en `SecretStr`, préfixe `STAGEPILOT_`, DRY_RUN par défaut ; une
  variable mal orthographiée est ignorée, donc DRY_RUN reste activé.

Constats et suites :

| Constat | Gravité | Suite |
|---|---|---|
| Le garde-fou ne lit que `config/profile.yaml`. Si le profil est déplacé (`STAGEPILOT_PROFILE_PATH`), il laisse tout passer sans prévenir. | faible | phase 1 : même chemin de profil que l'application, état du garde-fou affiché par `stagepilot doctor` |
| Les secrets passés au conteneur par `env_file` sont visibles avec `docker inspect`. | faible (l'accès à Docker équivaut déjà à root) | guide de migration vers un serveur : secrets Docker montés en fichiers |
| Les hooks externes (pre-commit-hooks, gitleaks) ne sont pas suivis par Dependabot. | info | `pre-commit autoupdate --freeze` au début de chaque phase (voir `CLAUDE.md`) |
| Les règles de refus de `.claude/settings.json` n'ont pas été vérifiées en conditions réelles : le dossier `.claude/` a été créé en cours de session. Leur syntaxe suit la documentation officielle. | info | vérification au début de la prochaine session |
| Non exécutés en local, faute de Docker : construction de l'image, `compose.yaml`, test de fumée, audits en ligne de zizmor. | info | validés par la CI le 2026-12-07 |

### Point de contrôle : à faire par l'utilisateur

1. Créer le dépôt public sur GitHub, sans README, licence ni `.gitignore` générés.
2. Pousser `main` vers ce dépôt.
3. Vérifier dans l'onglet **Actions** que les trois jobs passent : `make check`, `pip-audit` et
   `Docker image`.
4. Dans les réglages de sécurité du dépôt (**Settings**), vérifier ou activer : Dependabot alerts,
   Dependabot security updates, secret scanning et push protection, et le signalement privé de
   vulnérabilités (« Private vulnerability reporting »).

## Phase 1 : profil, documents maîtres, historique

**État :** à venir : plan à présenter et à valider. Ce que l'utilisateur fournira : la clé
de l'API Claude, saisie par lui-même dans `.env`, son CV en PDF, son fichier Excel de suivi et ses
réponses à l'entretien de la fiche profil.
