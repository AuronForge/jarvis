# AuronForge — Padrões Corporativos de Produto & Engenharia (Base Local)

> Esta base serve como exemplo e fallback local da **Alexandria** (Segundo Cérebro / Knowledge Bases).

## Padrões Arquiteturais
- Preferir arquiteturas **local-first, cloud-ready** com contratos REST/JSON explícitos.
- Separar raciocínio de IA (JSON estruturado validado por schema) de renderização determinística de artefatos.
- Documentar toda decisão arquitetural relevante como ADR e registrar no Decision Log.

## Segurança por Design
- Nunca gravar chaves de API ou segredos dentro de artefatos exportáveis.
- Validar caminhos de arquivos contra path traversal em endpoints de upload/download.
- Desabilitar execução de CLIs locais em ambientes Cloud/VPS públicos.

## Qualidade de Produto
- Toda etapa deve passar por revisão humana explícita (Decision Gate).
- User Stories precisam de critérios de aceite verificáveis em formato BDD (Dado/Quando/Então).
