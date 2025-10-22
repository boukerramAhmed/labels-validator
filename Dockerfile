# Dockerfile pour le webhook mutating Kubernetes avec uv

FROM python:3.11-slim as builder

# Argument pour déterminer si on installe les dépendances de dev
ARG INSTALL_DEV=false

# Installation d'uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/

# Création du répertoire de travail
WORKDIR /app

# Copie des fichiers de configuration ET du README
COPY pyproject.toml uv.lock* README.md* ./

# Créer un README.md vide si inexistant
RUN touch README.md

# Installation des dépendances
RUN --mount=type=cache,target=/root/.cache/uv \
    if [ "$INSTALL_DEV" = "true" ]; then \
        echo "Installing with dev dependencies..."; \
        uv pip install --system --no-cache ".[dev]"; \
    else \
        echo "Installing production dependencies only..."; \
        uv pip install --system --no-cache .; \
    fi

# Copie du code source
COPY . .

# ============================================
# Stage de développement (avec tous les outils)
# ============================================
FROM python:3.11-slim as development

# Installation d'uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/

# Installation des outils système
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
        git \
        vim \
        && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

# Variables d'environnement
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH="/app"

WORKDIR /app

# Copie des packages Python depuis le builder avec dev deps
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Copie du projet
COPY . .

EXPOSE 8080

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080", "--reload"]

# ============================================
# Stage final de production
# ============================================
FROM python:3.11-slim as production

# Labels pour les métadonnées
LABEL maintainer="your.email@example.com" \
      description="Kubernetes Mutating Admission Webhook" \
      version="1.0.0"

# Variables d'environnement
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH="/app"

# Création d'un utilisateur non-root
RUN groupadd --gid 1000 webhook && \
    useradd --uid 1000 --gid webhook --shell /bin/bash --create-home webhook

# Installation des outils système nécessaires
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
        && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

# Création du répertoire de travail
WORKDIR /app

# Copie des packages Python depuis le builder (prod only)
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Copie du code source
COPY --chown=webhook:webhook . .

# Création des répertoires pour les certificats
RUN mkdir -p /app/certs && \
    chown -R webhook:webhook /app/certs

# Switch vers l'utilisateur non-root
USER webhook

# Exposition du port
EXPOSE 8443

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f -k https://localhost:8443/health || exit 1

# Point d'entrée par défaut
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8443", \
     "--ssl-keyfile", "/app/certs/tls.key", "--ssl-certfile", "/app/certs/tls.crt"]