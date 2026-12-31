# Stage 1: Build TypeScript Shared Contracts & React Web UI
FROM node:22-slim AS web-builder
WORKDIR /app
COPY package.json ./
COPY packages/shared ./packages/shared
COPY packages/cli ./packages/cli
COPY packages/web ./packages/web
RUN npm install --no-audit --no-fund && npm run build:web

# Stage 2: Python Core Engine serving REST + SSE + compiled Web UI
FROM python:3.12-slim
WORKDIR /app

COPY engine/pyproject.toml ./engine/pyproject.toml
COPY engine/src ./engine/src
RUN pip install --no-cache-dir ./engine

COPY skills ./skills
COPY playbooks ./playbooks
COPY knowledge ./knowledge
COPY --from=web-builder /app/packages/web/dist ./packages/web/dist

ENV PF_ENGINE_HOST=0.0.0.0 \
    PF_ENGINE_PORT=4304 \
    PF_ENABLE_LOCAL_CLIS=false \
    PF_WORKSPACES_DIR=/data/workspaces \
    JARVIS_SKILLS_DIR=/app/skills \
    JARVIS_PLAYBOOKS_DIR=/app/playbooks \
    JARVIS_KNOWLEDGE_DIR=/app/knowledge

VOLUME ["/data/workspaces"]
EXPOSE 4304

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:4304/api/health')"

CMD ["uvicorn", "productforge_engine.api.app:app", "--host", "0.0.0.0", "--port", "4304"]
