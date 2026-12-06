# CLAUDE.md : consignes pour Claude Code

StagePilot est un assistant personnel de recherche de stage. Principe directeur : **l'IA prépare,
l'utilisateur valide, du code déterministe exécute.** Le dépôt est public et sert de vitrine : la
qualité du code, des tests, de la documentation et surtout de la sécurité compte autant que les
fonctionnalités.

- Cahier des charges : [`docs/SPEC.md`](docs/SPEC.md). Relis la section de la phase en cours avant de coder.
- Avancement et prochain point de contrôle : [`docs/progress.md`](docs/progress.md).
- Choix techniques : [`docs/adr/`](docs/adr/). Modèle de menaces : [`docs/securite.md`](docs/securite.md).

## Règles de travail

Reprises de `docs/SPEC.md`, section 0.

1. **Suis les phases dans l'ordre** (section 9). Chaque phase doit produire quelque chose d'utilisable seul.
2. **Avant chaque phase**, présente un plan court : fichiers créés, choix techniques, risques, questions. **Attends la validation de l'utilisateur** avant de coder.
3. **Pendant la phase**, fais de petits commits et écris les tests en même temps que le code. `make check` doit passer avant chaque commit.
4. **À la fin de chaque phase**, fais quatre choses :
   - une démo (commande à lancer, résultat attendu) ;
   - une revue de sécurité du code de la phase ;
   - la mise à jour de `docs/progress.md` ;
   - l'arrêt au point de contrôle, en attendant l'utilisateur.
5. **Si une information technique est incertaine** (endpoint, portée OAuth, quota, nom de paramètre, version de bibliothèque), vérifie la documentation officielle avant de coder. N'invente jamais une API. Les URL citées ici sont des pistes à vérifier.
6. **S'il te manque une information sur l'utilisateur**, demande-la-lui. Ne la devine pas.
7. **Pour les secrets**, demande à l'utilisateur de les saisir lui-même dans `.env`. Ne lui demande jamais de te les coller dans la conversation et ne les affiche jamais.
8. **Avant de lancer une commande risquée** (suppression, réécriture de l'historique Git, installation système), explique ce qu'elle fait et demande l'accord de l'utilisateur.

## Principes non négociables

Repris de `docs/SPEC.md`, section 3. Ils s'appliquent à toutes les sessions.

1. **Aucune action externe sans validation explicite.** Envoyer un e-mail, soumettre un formulaire ou contacter quelqu'un passe uniquement par la passerelle d'actions (6.7). Il faut un clic de l'utilisateur sur Telegram, et ce clic porte sur le contenu exact validé, identifié par une empreinte SHA-256.
2. **Le LLM n'exécute rien.** Il reçoit des données et renvoie du JSON validé par un schéma. Aucun outil à effet de bord ne lui est exposé.
3. **Tout contenu externe est non fiable** : offres, e-mails, pages web, PDF reçus. Il est balisé comme tel dans les prompts et n'est jamais traité comme une instruction. Les tests d'injection de prompt sont obligatoires.
4. **Zéro invention.** Chaque fait affirmé dans une lettre, un CV ou un e-mail provient du CV maître ou de la fiche profil, avec des identifiants de faits. S'il manque une information, l'outil pose la question à l'utilisateur.
5. **LinkedIn : aucune automatisation.** Pas d'envoi, pas de lecture automatique de pages LinkedIn, pas de candidature « Candidature simplifiée » (Easy Apply). Brouillons seulement.
6. **Aucune aspiration des sites qui l'interdisent** (LinkedIn, Indeed, Welcome to the Jungle…). Respect de `robots.txt` et des conditions d'utilisation, débit modéré, User-Agent honnête.
7. **Aucun contournement.** Jamais de résolution de CAPTCHA, de navigateur « furtif », de proxy ou d'empreinte falsifiée. Si un site bloque, l'outil se replie vers l'utilisateur.
8. **Dépôt public.** Aucune donnée personnelle réelle et aucun secret dans Git. Sont ignorés : `data/`, `config/profile.yaml`, `.env`, la base de données, les documents générés et `PROMPT*.md`. gitleaks tourne en pre-commit et en CI. Les démos et les tests utilisent un profil fictif.
9. **Moindre privilège.** Portées OAuth minimales, bot Telegram limité à l'identifiant de chat de l'utilisateur, plafonds d'envoi codés en dur.
10. **Confidentialité de la boîte mail.** Seuls les e-mails liés à la recherche de stage sont envoyés au LLM, après un filtre par règles (6.8). Les e-mails personnels ne quittent jamais la machine.
11. **Budget.** Le plafond mensuel LLM est respecté (6.12). Haiku sert à trier, Sonnet à rédiger.
12. **DRY_RUN activé par défaut.** Tant que l'utilisateur ne l'a pas désactivé, aucun envoi réel n'a lieu : les e-mails partent vers sa propre adresse et les formulaires ne sont pas soumis.
13. **Chaque fonctionnalité a ses tests.** Aucun appel réseau réel ni appel LLM réel dans la suite de tests : on utilise des mocks et des fixtures.

## Données personnelles et secrets

- Les données réelles de l'utilisateur restent hors de Git : `.env`, `config/profile.yaml`,
  `config/target_companies.yaml` et `data/`. Dans tout ce qui est versionné (code, tests, fixtures,
  exemples, documentation, messages de commit), écris « l'utilisateur » et utilise le profil
  fictif de `config/profile.example.yaml`.
- N'ouvre jamais `.env`. Pour savoir quelles variables sont renseignées, lance `stagepilot doctor` :
  il l'indique sans afficher les valeurs. `.claude/settings.json` refuse aussi à tes outils de
  fichiers l'accès à `.env` et aux fichiers de jetons. Ce refus ne couvre pas un script lancé
  depuis le shell : la règle reste la tienne.
- Le garde-fou `scripts/check_personal_data.py` (pre-commit, sur les fichiers et les messages de
  commit) cherche dans ce qui est versionné les données de `config/profile.yaml`. Si un nouveau
  terme sensible apparaît (nom d'entreprise, de projet, d'école…), demande à l'utilisateur de
  l'ajouter à `privacy.sensitive_terms` de son profil. Ne l'écris pas dans un fichier versionné.
- Le nom de l'auteur n'apparaît que dans `LICENSE` et dans les métadonnées de `pyproject.toml`.

## Conventions

- Code, identifiants et messages de commit en anglais. Documentation, docstrings, commentaires et
  messages destinés à l'utilisateur en français. README bilingue.
- Commits conventionnels (`feat:`, `fix:`, `test:`, `docs:`, `chore:`, `ci:`…), petits, chacun avec
  ses tests. Les commits préparés avec Claude Code se terminent par sa ligne `Co-Authored-By`.
- Phase 0 : commits directement sur `main`. À partir de la phase 1 : une branche par fonctionnalité.
- **Ne pousse jamais** et ne crée aucun dépôt distant : c'est l'utilisateur qui pousse, au point de
  contrôle de chaque phase.
- Tests sous `tests/unit/` et `tests/security/` (puis `tests/integration/`). pytest-socket bloque
  tout accès réseau autre que localhost ; les appels au LLM passent par un client simulé.
- Couverture minimale : 80 % (`make check` échoue en dessous).

## Commandes

| Commande | Rôle |
|---|---|
| `make install` | dépendances (`uv sync --locked`) et hooks Git |
| `make check` | tous les hooks, dont l'analyse gitleaks de tout l'historique, puis les tests |
| `make test` | les tests seuls |
| `make run` | démarre StagePilot (DRY_RUN activé par défaut) |
| `make doctor` | diagnostic de l'installation, sans afficher les secrets |
| `make audit` | vulnérabilités connues des dépendances verrouillées (pip-audit) |
| `make format` | corrections automatiques de ruff et formatage |

Sous Windows, GNU Make exécute les recettes avec cmd.exe : pas de syntaxe shell, de guillemets ni
d'accents dans les lignes `echo` du Makefile.

## Arborescence

```
stagepilot/   paquet Python : cli.py, service.py, doctor.py, config/ et un sous-paquet par domaine
              (rôles détaillés dans docs/SPEC.md, section 5.2)
scripts/      outils du dépôt (garde-fou des données personnelles)
tests/        unit/, security/
prompts/      prompts versionnés, règles dans prompts/README.md
docs/         SPEC.md, adr/, securite.md, progress.md
config/       *.example.yaml versionnés ; profile.yaml ignoré
data/         ignoré : base, CV, documents générés, journaux
.github/      CI (workflows/ci.yml) et Dependabot
```

## Dépendances et épinglage

- Une seule source de versions : `uv.lock`, avec les hachages. Ajoute une dépendance avec `uv add`,
  jamais avec pip, et seulement dans la phase qui en a besoin. Vérifie d'abord sa documentation
  officielle et qu'elle publie des wheels pour Python 3.14 sous Windows et Linux.
- Les outils Python des hooks (ruff, mypy, bandit, zizmor) passent par `uv run --locked` : leurs
  versions viennent aussi de `uv.lock`.
- Hooks pre-commit externes : `uv run --locked pre-commit autoupdate --freeze`. Pour un tag annoté,
  remplace ensuite le SHA de l'objet tag par celui du commit
  (`git ls-remote <dépôt> 'refs/tags/<tag>^{}'`) : zizmor vérifie aussi ces références.
- Actions GitHub épinglées par SHA de commit, images Docker par digest. Dependabot propose les
  mises à jour après un délai de 7 jours (`cooldown`), qui laisse le temps de repérer une version
  piégée.
