---
id: security-qa-audit
name: Auditoria Determinística AppSec, Pentest, QA & LGPD
kind: deterministic
roles: [appsec, qa, legal_dpo]
stages: [security_qa]
entrypoint: run.py
description: Verifica cobertura STRIDE/OWASP, presença de cenários de Pentest, casos de teste QA e mapeamento LGPD (0 tokens).
---

# Skill Determinística — Security & QA Audit
Audita a completude da etapa `security_qa` verificando:
- Cobertura de categorias STRIDE no Threat Model.
- Cenários concretos de Pentest com severidade e critério de aprovação.
- Stories de segurança prontas para injeção no Backlog.
- Casos de teste de QA cobrindo happy-path e caminhos negativos.
