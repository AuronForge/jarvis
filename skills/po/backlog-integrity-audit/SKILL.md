---
id: backlog-integrity-audit
name: Auditoria Determinística de Backlog (BDD, Ciclos & Fibonacci)
kind: deterministic
roles: [po, qa]
stages: [backlog]
entrypoint: run.py
description: Verifica critérios BDD, pontos Fibonacci, vínculos com épicos e detecta dependências circulares no backlog (0 tokens).
---

# Skill Determinística — Backlog Integrity Audit
Executa verificações estruturais no backlog sem custo de tokens:
- Valida se toda User Story referencia um `epic_id` existente.
- Verifica se toda Story possui ao menos 1 critério de aceite verificável.
- Verifica se os story points seguem a escala Fibonacci (1, 2, 3, 5, 8, 13).
- Executa busca em profundidade (DFS) para detectar ciclos de dependência entre stories.
