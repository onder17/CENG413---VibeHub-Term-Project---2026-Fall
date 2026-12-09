# Product

> Team-owned product intent. Written in the vibe-coder's language.
> Agents: record business rules the vibe-coder states in chat here (their words), and
> update the matching `docs/FEATURES.md` row in the same change-set.

## What this is

CENG413 dönem projesi için geliştirilen **Gereksinim, Sprint ve Test Takip Sistemi**. Yazılım geliştirme yaşam döngüsünde gereksinimlerden test sonuçlarına kadar uçtan uca izlenebilirlik sağlar.

## Who it is for

- **Proje Yöneticisi (PM):** Proje ve sprint takibini yönetir.
- **İş Analisti (BA):** Proje, epic ve gereksinimleri tanımlar.
- **QA Analisti:** Test senaryolarını, adımlarını ve test sonuçlarını takip eder.

## Rules (agreed with the vibe-coder)

- **İzlenebilirlik modeli:** Proje kayıtları `Project -> Epic -> Sprint -> Requirement -> Test Case -> Test Result` zincirinde izlenir; her test senaryosunun çalıştırma geçmişi ve en güncel durumu gösterilir.
- **Rol kapsamı:** Sistem 3 ana role (PM, BA, QA Analisti) yönelik tasarlanır; rol seçici yalnızca arayüz yönlendirmesini değiştirir, yetkilendirme sağlamaz.
- **Test sonucu:** Sonuç durumu `Geçti`, `Kaldı` veya `Bloke` olarak kaydedilir; yürüten kişi/rol, notlar ve yürütme zamanı test senaryosuyla birlikte tutulur.
- **Ortam güvenliği:** `DATABASE_URL` ve `REDIS_URL` gibi gizli bağlantı dizeleri hiçbir sayfada, logda veya kaynak kodda gösterilmez; yalnızca yapılandırma durumu ve erişilebilirlik bilgisi sunulur.
- **Başlangıç dayanıklılığı:** Yerel geliştirmede `DATABASE_URL` tanımlı olmasa bile uygulama ve `/healthz`, `/readyz` sağlık uçları çökmeden çalışır.
- **Arayüz ve görsel erişilebilirlik:** Tüm sayfalar harici CDN kullanmadan sol dikey navigasyon menüsü, üst rol/dil çubuğu, koyu yarı saydam SaaS teması ve `#0842a5` tonlu `GradientASCII` WebGL2 arka planı ile sunulur; WebGL2 desteği yoksa statik CSS fallback'e geçilir ve `prefers-reduced-motion` tercihine uyulur.
- **Dil desteği:** Arayüz Türkçe (`tr`, varsayılan) ve İngilizce (`en`) olarak çift dilli sunulur; sağ üst dil anahtarı (`POST /set-lang`) `lang` çerezini günceller ve form/veritabanı anahtarlarını değiştirmeden tüm metinleri çevirir.
- **POBS marka ve açılış deneyimi:** Sol üst marka alanında POBS maskotu gösterilir. Tam ekran tanıtım videosu tarayıcı oturumu boyunca yalnızca ilk açılışta sesli oynatılır; sonraki yenileme ve sayfa gezinmelerinde video tekrar gösterilmez veya oynatılmaz.

## Out of scope (for now)

- Canlı durum hesaplama (live status calculation)
- Kullanıcı girişi / SSO ve rol bazlı yetkilendirme (rol seçici yalnızca arayüz tercihidir)
