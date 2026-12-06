# Features

> Thin capability index for agents — **one line per capability**.
> New or changed capability → add/update one row in the same change-set as the code.
> `ssot` = the code path that is the source of truth (not a doc essay).
> Summaries may use the product language; ids, headers and status values stay English.

| id | status | summary | path | depends_on | conflicts_with | ssot |
|----|--------|---------|------|------------|----------------|------|
| health-probes | shipped | Kimlik doğrulamasız `/healthz`, `/readyz` ve gizli veri sızdırmayan `/status` uçları | `app/routers/health.py` | — | — | `app/routers/health.py` |
| dashboard | shipped | Türkçe ana sayfa, rol özeti, izlenebilirlik modeli ve navigasyon | `app/routers/dashboard.py` | health-probes | — | `app/routers/dashboard.py` |
| projects-crud | shipped | PostgreSQL destekli proje listeleme ve oluşturma | `app/routers/projects.py` | health-probes | — | `app/db.py` |
| requirements-crud | shipped | Projeye bağlı gereksinim listeleme ve oluşturma | `app/routers/requirements.py` | projects-crud | — | `app/db.py` |
| traceability-full | planned | Epic, Sprint, Test Case, Test Step, Test Result ve canlı durum hesaplama | — | requirements-crud | — | — |

## Status values

`planned` · `wip` · `shipped` · `deprecated`
