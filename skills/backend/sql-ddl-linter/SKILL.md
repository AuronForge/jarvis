---
id: sql-ddl-linter
name: Linter Determinístico SQL / DDL
kind: deterministic
roles: [backend, data_ai, architect]
stages: [architect]
entrypoint: run.py
description: Valida declarações CREATE TABLE, PRIMARY KEY, parênteses balanceados e índices no schema.sql (0 tokens).
---

# Skill Determinística — SQL DDL Linter
Inspeciona o `schema.sql` garantindo presença de tabelas `CREATE TABLE`, chaves primárias, parênteses balanceados e ausência de comandos destrutivos inesperados.
