---
id: stage-consistency-audit
name: Auditoria Determinística de Completude & Consistência
kind: deterministic
roles: [pmo, qa]
stages: [discovery, strategy, backlog, architect]
entrypoint: run.py
description: Audita completude dos campos críticos, cobertura entre etapas e aderência básica antes do Decision Gate (0 tokens).
---

# Skill Determinística — Stage Consistency Audit
Calcula um score determinístico (0–100) verificando a completude estrutural da etapa atual em relação às etapas já aprovadas do projeto.
