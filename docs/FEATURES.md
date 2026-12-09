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
| role-selector | shipped | Üst çubukta PM/BA/QA arayüz tercihi, güvenli cookie ve role göre kısa yönlendirme | `app/main.py`, `app/templates/base.html` | — | — | `app/main.py` |
| dark-saas-ui | shipped | Sol dikey kenar çubuğu, üst rol/dil çubuğu, `#0842a5` WebGL2 `GradientASCII` arka planı ve koyu yarı saydam SaaS teması | `app/static/`, `app/templates/base.html` | — | — | `app/static/js/gradient-ascii.js` |
| pobs-brand-intro | shipped | Ölçüsü sabitlenmiş POBS maskotu ve oturum başına bir kez ekranı dolduran intro; oran farkında kenar çubuklarını kaldırmak için görüntüyü ortalayarak hafifçe kırpar, hata veya autoplay engelinde uygulamayı açar | `app/templates/base.html`, `app/static/js/site-intro.js`, `app/static/css/main.css`, `app/templating.py` | dark-saas-ui | — | `app/templates/base.html` |
| i18n-tr-en | shipped | `POST /set-lang` çerezi ve merkezi `app/i18n.py` sözlüğü ile tüm sayfalarda TR/EN çift dil desteği | `app/i18n.py`, `app/main.py`, `app/templating.py` | — | — | `app/i18n.py` |

## Status values

`planned` · `wip` · `shipped` · `deprecated`
