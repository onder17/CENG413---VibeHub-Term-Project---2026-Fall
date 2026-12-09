# Features

> Thin capability index for agents — **one line per capability**.
> New or changed capability → add/update one row in the same change-set as the code.
> `ssot` = the code path that is the source of truth (not a doc essay).
> Summaries may use the product language; ids, headers and status values stay English.

| id | status | summary | path | depends_on | conflicts_with | ssot |
|----|--------|---------|------|------------|----------------|------|
| health-probes | shipped | Kimlik doğrulamasız `/healthz`, `/readyz` ve gizli veri sızdırmayan `/status` uçları | `app/routers/health.py` | — | — | `app/routers/health.py` |
| dashboard | shipped | Türkçe ana sayfa, kayıt sayaçları, rol özeti ve izlenebilirlik navigasyonu | `app/routers/dashboard.py` | health-probes | — | `app/db.py` |
| projects-crud | shipped | PostgreSQL destekli proje listeleme ve oluşturma | `app/routers/projects.py` | health-probes | — | `app/db.py` |
| requirements-crud | shipped | Projeye bağlı gereksinim listeleme ve oluşturma; isteğe bağlı Epik/Sprint ataması | `app/routers/requirements.py` | projects-crud, epics-crud, sprints-crud | — | `app/db.py` |
| epics-crud | shipped | Projeye bağlı Epik listeleme ve oluşturma | `app/routers/epics.py` | projects-crud | — | `app/db.py` |
| sprints-crud | shipped | Projeye bağlı Sprint (ad, hedef, tarih aralığı, durum) listeleme ve oluşturma | `app/routers/sprints.py` | projects-crud | — | `app/db.py` |
| test-cases-crud | shipped | Gereksinime bağlı Test Senaryosu (başlık, açıklama, öncelik) ve senaryoya bağlı sıralı Test Adımı listeleme ve oluşturma | `app/routers/test_cases.py` | requirements-crud | — | `app/db.py` |
| traceability-full | shipped | Proje/Epik/Sprint/Gereksinim/Test Senaryosu zinciri ve senaryo başına en güncel test durumu | `app/routers/traceability.py` | test-cases-crud, test-results | — | `app/db.py` |
| test-results | shipped | Test senaryosuna bağlı Geçti/Kaldı/Bloke sonucu, yürüten, notlar ve geçmiş listesi | `app/routers/test_results.py` | test-cases-crud | — | `app/db.py` |
| role-selector | shipped | PM/BA/QA arayüz tercihi, güvenli cookie ve role göre kısa yönlendirme | `app/main.py`, `app/templates/base.html` | — | — | `app/main.py` |

## Status values

`planned` · `wip` · `shipped` · `deprecated`
