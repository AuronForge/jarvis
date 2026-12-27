---
id: diagram-linter
name: Linter Determinístico Mermaid & sequencediagram.org
kind: deterministic
roles: [architect, backend]
stages: [strategy, architect]
entrypoint: run.py
description: Valida sintaxe básica de diagramas Mermaid (.mmd) e sequencediagram.org (.sd) antes da exportação (0 tokens).
---

# Skill Determinística — Diagram Linter
Garante que diagramas Mermaid possuam cabeçalho válido e nenhum bloco quebrado, e que arquivos `sequencediagram.org` tenham `title`, `participant`, setas válidas (`->`/`-->`) e blocos `alt`/`opt`/`loop` fechados com `end`.
