FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# curl + certificats + git (la CLI Mistral a besoin de curl pour s'installer
# et de git pour détecter la racine du projet)
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl ca-certificates git \
    && rm -rf /var/lib/apt/lists/*

# uv : gestion des dépendances Python du worker
RUN pip install --no-cache-dir uv

# CLI Mistral (fournit `mistral dev`, `mistral workflows`, etc.)
# Le test final fait échouer le build si l'installation a échoué.
RUN curl -fsSL https://mistral.ai/cli/install.sh | bash \
    && test -x /root/.mistral/bin/mistral
ENV PATH="/root/.mistral/bin:${PATH}"

# Arborescence du projet telle qu'attendue par `mistral dev` :
# /app/mistral.json + /app/apps/worker/{pyproject.toml,src/...}
WORKDIR /app
COPY mistral.json ./mistral.json
COPY apps/worker/pyproject.toml apps/worker/pyproject.toml
COPY apps/worker/src/ apps/worker/src/
RUN cd apps/worker && uv sync

# Le worker reste actif et s'enregistre auprès de Mistral Studio.
# Les variables (MISTRAL_API_KEY, VEILLE_SOURCES, PUBLISH_URL, ...) passent
# par l'environnement du docker-compose, jamais en dur ici.
CMD ["mistral", "dev"]
