# Image de StagePilot : dépendances figées par uv.lock, exécution sans privilèges.
# Les images de base sont épinglées par digest ; Dependabot propose les mises à jour.
# Pas de directive « # syntax= » : elle téléchargerait un frontend non épinglé, et celui
# intégré à Docker (BuildKit) gère déjà RUN --mount.

FROM ghcr.io/astral-sh/uv:0.13.13@sha256:b22461f453ec935bce4a4c3f81f6a0b108868936a28d19ba268187a561bb27af AS uv

# ----------------------------------------------------------------------------- construction
FROM python:3.15-slim-trixie@sha256:08a4c22c92b79ec821a7ad49768480039ee5b7accac3955228e75366e30abc8e AS builder

COPY --from=uv /uv /bin/uv

# Python de l'image (pas de téléchargement), bytecode précompilé, cache monté séparément.
ENV UV_PYTHON_DOWNLOADS=0 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /app

# Les dépendances d'abord : cette couche reste en cache tant que uv.lock ne change pas.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-dev --no-install-project --no-editable

# Puis le projet, installé comme un paquet ordinaire : l'image finale n'a pas besoin des sources.
COPY . /app
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-editable

# ----------------------------------------------------------------------------- exécution
FROM python:3.15-slim-trixie@sha256:08a4c22c92b79ec821a7ad49768480039ee5b7accac3955228e75366e30abc8e AS runtime

LABEL org.opencontainers.image.title="StagePilot" \
      org.opencontainers.image.description="Assistant personnel de recherche de stage" \
      org.opencontainers.image.licenses="MIT"

# Utilisateur sans privilèges. L'UID 1000 correspond en général à l'utilisateur de l'hôte,
# ce qui lui permet d'écrire dans le dossier ./data monté par compose.yaml.
RUN groupadd --gid 1000 stagepilot \
    && useradd --uid 1000 --gid 1000 --no-create-home --home-dir /nonexistent \
       --shell /usr/sbin/nologin stagepilot \
    && mkdir -p /app/data /app/config \
    && chown stagepilot:stagepilot /app/data

# L'environnement appartient à root : le service ne peut pas modifier son propre code.
COPY --from=builder /app/.venv /app/.venv

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
USER stagepilot

CMD ["stagepilot", "run"]
