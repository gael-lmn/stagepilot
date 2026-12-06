# Sécurité de StagePilot

> **État : phase 0 (fondations).** Seules les protections du dépôt, de la chaîne de développement
> et du conteneur sont en place. Pour les autres menaces, ce document indique la phase qui apportera
> les mesures. Il est complété à chaque phase, avec la revue de sécurité de fin de phase.

## Actifs

| Actif | Pourquoi il est sensible |
|---|---|
| Boîte Gmail de l'utilisateur | messages personnels, envoi de messages en son nom |
| Secrets (`.env`, jetons OAuth) | accès à Gmail et au bot Telegram, facturation de l'API Claude |
| Données personnelles (profil, CV, historique, contacts) | vie privée de l'utilisateur et de ses contacts, RGPD |
| Réputation de l'utilisateur | un envoi erroné, inventé ou en masse nuit à ses candidatures |

## Modèle de menaces (STRIDE)

Légende STRIDE : **S**poofing (usurpation), **T**ampering (altération), **R**epudiation
(contestation), **I**nformation disclosure (fuite), **D**enial of service (déni de service),
**E**levation of privilege (élévation de privilèges).

| Menace | STRIDE | Mesures | Phase |
|---|---|---|---|
| Fuite par le dépôt public | I | voir « Mesures en place » | 0, en place |
| Dépendance, action ou image compromise | T, E | voir « Mesures en place » | 0, en place |
| Fuite de secrets à l'exécution (journaux, messages d'erreur) | I | secrets typés `SecretStr`, `doctor` sans valeurs ; jamais de secret dans les journaux | 0, puis chaque phase |
| Offre piégée (fausses consignes dans une offre) | T, E | contenu balisé non fiable, sorties JSON validées, aucune action décidée par le LLM, tests d'injection | 2 et 4 |
| E-mail malveillant (demande de transfert, hameçonnage) | S, T, E | filtre par règles avant le LLM, contenu non fiable, passerelle d'actions, tests d'injection | 6 |
| PDF piégé (instructions cachées, fichier malformé) | T, D, E | texte extrait traité comme non fiable, limites de taille, aucune exécution, tests adverses | 6 |
| Page de site carrière piégée (fausses consignes, formulaire trompeur) | T, E | contenu non fiable, adaptateurs d'ATS déterministes, captures d'écran, validation de l'utilisateur, repli au moindre doute | 7 |
| Usurpation du bot Telegram | S, E | bot limité à l'identifiant de chat de l'utilisateur | 3 |
| Envoi non voulu ou en masse | T, R | DRY_RUN par défaut, passerelle d'actions (empreinte SHA-256 du contenu validé, plafonds codés en dur, expiration, idempotence), journal d'audit | 0 (DRY_RUN), puis 5 |
| Dépassement du budget LLM | D | plafond mensuel, garde-fou budgétaire, coût journalisé par appel | 1 et 2 |
| Vol ou compromission du PC | I | chiffrement du disque recommandé (BitLocker), jetons OAuth hors du dépôt avec permissions restreintes, purge RGPD (`/purge`) | 5 à 8 |
| Évasion ou détournement du conteneur | E | voir « Mesures en place » | 0, en place |

## Mesures en place (phase 0)

### Données personnelles et secrets hors de Git

- `.gitignore` exclut `.env`, `config/*.yaml` (sauf les `*.example.yaml`), `data/`, les bases
  SQLite, les fichiers de jetons OAuth et `PROMPT*.md`.
- Le hook `forbidden-files` refuse ces fichiers même ajoutés de force (`git add -f`).
- Le garde-fou `scripts/check_personal_data.py` cherche les données du profil réel
  (`config/profile.yaml` : nom, e-mail, téléphone, école, termes sensibles) dans chaque fichier
  indexé et dans chaque message de commit. Il normalise accents et casse, gère les séparateurs et
  les formats de téléphone, et bloque le commit en cas de doute (fichier illisible, profil
  inutilisable). Il n'affiche jamais la donnée trouvée, seulement le fichier, la ligne et le type.
- gitleaks analyse les modifications indexées à chaque commit, et tout l'historique Git dans
  `make check`, donc aussi en CI.
- Les tests `tests/security/` vérifient que les chemins sensibles sont ignorés, qu'aucun fichier
  ignoré n'est suivi par Git, et le comportement du garde-fou sur un profil fictif.
- La version publique du cahier des charges (`docs/SPEC.md`) ne contient aucune donnée personnelle.
  Les tests, exemples et démos utilisent des profils fictifs.

### Chaîne d'approvisionnement

- Toutes les dépendances Python sont verrouillées avec leurs hachages (`uv.lock`) et installées avec
  `--locked`, en local, en CI et dans Docker.
- pip-audit vérifie les dépendances verrouillées à chaque push sur `main`, sur chaque pull request
  et chaque lundi (`make audit`).
- Actions GitHub, hooks pre-commit et images Docker sont épinglés par SHA de commit ou par digest.
- zizmor analyse les workflows, Dependabot et la configuration pre-commit. En CI, ses audits en
  ligne détectent en plus les commits imposteurs et les actions vulnérables connues.
- Dependabot propose les mises à jour chaque semaine, après un délai de 7 jours : une version
  piégée a le temps d'être repérée et retirée avant d'arriver ici.

### Intégration continue

- Aucune permission par défaut (`permissions: {}`) ; chaque job ne reçoit que la lecture du dépôt.
- `persist-credentials: false` : le jeton de checkout n'est pas laissé dans `.git/config`.
- Le jeton GitHub n'est transmis qu'à l'étape d'audit en ligne de zizmor, en lecture seule.

### Conteneur

- Image construite en plusieurs étapes ; l'image finale ne contient que l'environnement installé.
- Exécution sous un utilisateur sans privilèges (UID 1000). L'environnement appartient à root :
  le service ne peut pas modifier son propre code.
- `compose.yaml` : système de fichiers en lecture seule (sauf `data/` et un `/tmp` en mémoire),
  aucune capacité Linux (`cap_drop: ALL`), `no-new-privileges`, profil monté en lecture seule,
  rotation des journaux.

### Configuration et assistant de développement

- `STAGEPILOT_DRY_RUN` vaut `true` par défaut : aucun envoi réel n'est possible sans décision
  explicite de l'utilisateur (principe 12).
- Les secrets sont des `SecretStr` : ils n'apparaissent ni dans `repr()` ni dans les journaux.
  `stagepilot doctor` indique quelles variables sont renseignées sans afficher leur valeur.
- Toutes les variables commencent par `STAGEPILOT_` : une variable homonyme définie ailleurs sur la
  machine ne peut pas modifier StagePilot.
- `.claude/settings.json` refuse aux outils de fichiers de Claude Code la lecture et la modification
  de `.env`, des `.env.*` (sauf `.env.example`) et des fichiers de jetons. `CLAUDE.md` interdit en
  plus d'ouvrir `.env` par tout autre moyen.

## Risques résiduels connus

- **Le garde-fou ne tourne qu'en local.** Il a besoin du profil réel, qui n'existe pas en CI. Un
  commit fait sans les hooks (`--no-verify`, autre machine) échappe donc au contrôle des données
  personnelles. gitleaks, lui, tourne aussi en CI, mais il cherche des secrets, pas des données
  personnelles.
- **Les fichiers binaires ne sont pas analysés** par le garde-fou (images, PDF). Les captures de la
  vitrine seront donc faites avec le profil fictif.
- **Le nom et l'adresse e-mail de l'auteur sont publics.** C'est un choix : le nom figure dans
  `LICENSE` et `pyproject.toml`, l'adresse dans les métadonnées des commits.
- **L'historique Git est définitif.** Un secret poussé une fois doit être considéré comme compromis
  et révoqué. Réécrire l'historique n'efface pas les copies déjà faites.
- **Les règles de refus de Claude Code ont des limites.** Elles couvrent ses outils de fichiers et
  les commandes shell qu'il sait analyser (`cat`, `head`, redirections…), pas un script Python qui
  ouvrirait le fichier lui-même. La règle de `CLAUDE.md` reste la protection principale.
- **Les secrets sont en clair dans `.env`.** Leur protection repose sur le compte Windows de
  l'utilisateur et sur le chiffrement du disque.
- **Montage de `data/` sous Linux.** Le conteneur écrit avec l'UID 1000. Si l'utilisateur de l'hôte
  a un autre UID, il faut donner le dossier à l'UID 1000 (`sudo chown -R 1000:1000 data`).
- **Délai des alertes.** pip-audit et Dependabot ne connaissent que les vulnérabilités déjà
  publiées.

## Signaler une vulnérabilité

Merci de ne pas ouvrir de ticket public. Utilise le signalement privé de GitHub (onglet
**Security**, « Report a vulnerability »).
