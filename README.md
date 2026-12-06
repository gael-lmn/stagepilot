# StagePilot

[![CI](../../actions/workflows/ci.yml/badge.svg)](../../actions/workflows/ci.yml)

**Statut : en construction (phase 0, fondations).** · *Status: work in progress (phase 0, foundations).*

## Français

StagePilot est un assistant personnel de recherche de stage pour étudiant ingénieur. Il tient le
suivi des candidatures, sélectionne chaque jour les offres les plus pertinentes, prépare des
candidatures adaptées et les soumet à la validation de l'utilisateur sur Telegram.

Principe directeur : **l'IA prépare, l'utilisateur valide, du code déterministe exécute.**

- Rien ne part sans un clic explicite de l'utilisateur sur le contenu exact.
- Le modèle de langage n'exécute rien : il reçoit des données et renvoie du JSON validé par un schéma.
- Tout contenu externe (offres, e-mails, pages web, PDF) est traité comme non fiable.
- Aucune automatisation de LinkedIn, aucun contournement de protection, aucune aspiration interdite.
- Mode simulation (`DRY_RUN`) activé par défaut.

Documentation : [cahier des charges](docs/SPEC.md) · [avancement](docs/progress.md) ·
[sécurité](docs/securite.md) · [choix de la stack](docs/adr/0001-stack.md)

### Développement

Prérequis : [uv](https://docs.astral.sh/uv/) et GNU Make.

```sh
make install   # dépendances et hooks Git
make check     # analyse, typage, sécurité et tests
make run       # démarre le service
```

## English

StagePilot is a personal internship-search assistant for engineering students. It tracks
applications, picks the most relevant offers every day, drafts tailored applications and submits
them to the user for approval on Telegram.

Guiding principle: **the AI drafts, the user approves, deterministic code executes.**

- Nothing is sent without an explicit click from the user on the exact content.
- The language model executes nothing: it receives data and returns schema-validated JSON.
- All external content (job offers, emails, web pages, PDFs) is treated as untrusted.
- No LinkedIn automation, no bypassing of protections, no forbidden scraping.
- Simulation mode (`DRY_RUN`) is on by default.

The documentation is written in French. Development requires [uv](https://docs.astral.sh/uv/) and
GNU Make: `make install`, then `make check`.

## Licence / License

MIT, voir / see [LICENSE](LICENSE).
