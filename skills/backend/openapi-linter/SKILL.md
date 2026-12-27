---
id: openapi-linter
name: Linter Determinístico OpenAPI 3.1 (YAML)
kind: deterministic
roles: [backend, architect]
stages: [architect]
entrypoint: run.py
description: Faz parse YAML e valida estrutura OpenAPI 3.x (openapi, info, paths, responses) a custo zero de tokens.
---

# Skill Determinística — OpenAPI Linter
Verifica se o `openapi_yaml` gerado pela Tech Spec é YAML válido, declara versão `3.x`, `info.title`, pelo menos 1 rota em `paths` com métodos HTTP válidos e `responses` definidas.
