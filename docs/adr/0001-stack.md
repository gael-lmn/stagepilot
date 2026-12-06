# ADR 0001 : stack technique

- **Statut :** accepté le 2026-12-06 (phase 0). Le moteur de rendu PDF sera confirmé en phase 4.
- **Références :** `docs/SPEC.md`, sections 5.1, 6.5 et 6.12.

## Contexte

StagePilot doit :

- appeler l'API Claude pour extraire, classer, noter et rédiger, avec des sorties structurées ;
- piloter un bot Telegram, lire et envoyer des e-mails Gmail, remplir des formulaires de sites
  carrières avec un navigateur piloté ;
- produire des PDF (lettres, CV), lire des PDF et un fichier Excel, stocker l'historique en SQLite ;
- tenir dans un budget de moins de 10 € par mois, tourner d'abord sur le PC Windows de
  l'utilisateur, puis sur un serveur Linux (Docker) ;
- servir de vitrine en sécurité : environnement reproductible, outillage d'analyse, dépendances
  vérifiables.

## Décision

**Python 3.14, avec des dépendances gérées par uv.** Les bibliothèques suivent la recommandation de
la section 5.1. Chacune n'est ajoutée qu'à la phase qui l'utilise, après vérification de sa
documentation et de ses wheels pour Python 3.14.

| Besoin | Choix | État |
|---|---|---|
| Configuration et schémas | Pydantic v2, pydantic-settings, PyYAML | en place |
| Ligne de commande | Typer | en place |
| Qualité et sécurité | pytest, ruff, mypy (strict), bandit, pip-audit, gitleaks, zizmor, pre-commit | en place |
| Déploiement | Docker Compose (un service, un volume `data/`), exécution native possible | en place |
| API Claude | SDK officiel `anthropic` | prévu |
| Bot | `python-telegram-bot` (asynchrone) | prévu |
| Navigateur | Playwright pour Python | prévu |
| Base de données | SQLite en mode WAL, SQLAlchemy 2 et Alembic | prévu |
| Planification | APScheduler | prévu |
| Lecture de PDF et d'Excel, dédoublonnage | `pdfplumber` ou `pypdf`, `openpyxl`, `rapidfuzz` | prévu |
| Rendu PDF | Typst en piste principale, WeasyPrint en repli (voir plus bas) | à confirmer en phase 4 |

### Pourquoi Python

- C'est l'écosystème le plus fourni pour ce projet : SDK officiel de l'API Claude, Playwright,
  `python-telegram-bot`, client de l'API Gmail, lecture de PDF et d'Excel.
- Le typage strict (mypy) et Pydantic rendent explicites les contrats aux frontières : réponses du
  LLM, configuration, API externes. Une réponse qui ne respecte pas son schéma est rejetée.
- L'outillage de sécurité est mûr et s'intègre à pre-commit et à la CI : bandit, règles `S` de
  ruff, pip-audit.

### Pourquoi Python 3.14 et uv

- 3.14 est une branche stable, publiée en octobre 2025 et maintenue jusqu'en 2030 : pas de montée
  de version majeure à prévoir pendant le projet. Les images Docker officielles la fournissent
  (`python:3.14-slim-trixie`). La section 5.1 demandait « 3.12+ ».
- uv verrouille toutes les dépendances avec leurs hachages (`uv.lock`). Le même environnement est
  reproduit sur le PC de l'utilisateur, en CI et dans l'image Docker (`--locked` partout), et
  pip-audit vérifie exactement ce qui est installé.

## Options écartées

- **Java et Spring Boot.** Langage robuste et fortement typé, et il existe un SDK Java officiel pour
  l'API Claude. Mais la JVM demande plus de mémoire, ce qui pèse sur le budget d'un petit serveur.
  Spring Boot est surdimensionné pour un service mono-utilisateur sans interface web. Et
  l'écosystème est moins fourni pour la lecture de PDF et d'Excel et pour les bots Telegram.
- **TypeScript et Node.js.** Le SDK officiel existe et Playwright y est natif. Mais la lecture de
  PDF et d'Excel est moins mûre. Et l'arbre de dépendances npm est en général plus profond, ce qui
  élargit la surface d'attaque de la chaîne d'approvisionnement.

## Rendu PDF : décision reportée à la phase 4

| | Typst (paquet Python `typst`) | WeasyPrint (HTML/CSS et Jinja2) |
|---|---|---|
| Installation sous Windows | wheel prête à l'emploi (`win_amd64`), sans dépendance système | demande Pango, installé avec MSYS2 (`pacman -S mingw-w64-ucrt-x86_64-pango`) |
| Installation sous Docker | wheel Linux | paquets Debian |
| Gabarits | langage Typst | HTML et CSS, plus familiers |
| Données des offres | passées comme chaînes, affichées telles quelles | échappement automatique de Jinja2 à activer |

La phase 4 commencera par un prototype : une lettre et un CV avec accents, polices et mise en page
fidèle. Typst est retenu s'il passe ce prototype. Sinon, WeasyPrint dans Docker, et via MSYS2 pour
l'exécution native.

## API Claude : contraintes vérifiées le 2026-12-06

Les notes de vérification de `docs/SPEC.md` (sections 6.5 et 6.12) détaillent ces points.

- **Modèles :** `claude-haiku-5-5` pour trier, extraire et noter, `claude-sonnet-5-5` pour rédiger
  (principe 11).
- **Pas de réglage de température :** ces modèles renvoient une erreur 400 pour toute valeur non par
  défaut de `temperature`, `top_p` ou `top_k`. La stabilité vient des sorties structurées
  (`output_config.format`, revalidées par Pydantic), de consignes précises et du réglage `effort`.
- **Pas d'« outil avec schéma » pour obtenir du JSON :** Sonnet 5.5 refuse le choix forcé d'un outil.
- **Refus des classificateurs de sécurité :** une demande peut être déclinée par une réponse HTTP 200
  avec `stop_reason: "refusal"`, par exemple dans la catégorie `cyber`. Des offres en cybersécurité
  pourraient en provoquer à tort. Le code lit `stop_reason` avant le contenu, et compte les refus
  dans les statistiques.
  - Sonnet 5.5 : repli côté serveur avec `fallbacks: "default"` (bêta
    `server-side-fallback-2026-07-01`), qui retente la demande avec Claude Sonnet 5.
  - Haiku 5.5 : pas de repli côté serveur. L'offre est alors notée par les seules règles
    déterministes, signalée à l'utilisateur comme « notation dégradée », et jamais écartée en
    silence.

Ces points seront revérifiés dans la documentation au moment de coder le client (phases 1 et 2).

## Conséquences

- Un seul langage pour tout le projet, et un environnement identique en local, en CI et dans Docker.
- Le service doit tourner en natif sous Windows et dans Docker sous Linux : les deux chemins sont
  testés (CI Linux et image Docker, développement sous Windows).
- Risque : une bibliothèque sans wheel pour Python 3.14. Parade : vérification avant chaque ajout,
  et repli possible vers 3.13 si une dépendance indispensable manque.
- Le choix du moteur PDF reste ouvert jusqu'au prototype de la phase 4.
- Les refus du modèle imposent un chemin dégradé, testé avec un client simulé.
