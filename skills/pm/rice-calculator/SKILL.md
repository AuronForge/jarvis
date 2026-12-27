---
id: rice-calculator
name: Calculadora & Auditor RICE / MoSCoW
kind: deterministic
roles: [pm, po, business_finops]
stages: [strategy]
entrypoint: run.py
description: Calcula deterministicamente o score RICE, ordena o ranking de prioridades e detecta inconsistências MoSCoW (0 tokens).
---

# Skill Determinística — RICE Calculator
Calcula `RICE = round((reach * impact * confidence) / max(effort, 0.5), 2)` para cada item de escopo, ordena o ranking e sinaliza itens `Must` com esforço excessivo ou confiança baixa.
