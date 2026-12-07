# Visão geral dos containers

> Fonte: [documento mestre v3, §2.1](../documento-mestre-v3.md). Se mudar aqui, mude lá também.

Navegador → Next.js (telas + rewrite `/api`) → FastAPI → PostgreSQL. Três containers, nenhum serviço externo.

```mermaid
flowchart LR
  U[Navegador no balcão] -->|HTTP| F[Next.js<br/>telas + rewrite /api]
  F -->|/api/*| B[FastAPI<br/>routers → services]
  B -->|SQLAlchemy + psycopg 3| D[(PostgreSQL<br/>schema public)]
```
