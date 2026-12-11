# Yapay Zeka Kodlama Asistanı Kuralları - Hesap Kitap

Bu dosya Cursor, GitHub Copilot, Codex CLI, Claude vb. YZ araçları için bağlam ve kural dosyasıdır. Kod üretmeden önce oku.

## Proje Özeti
Hesap Kitap, ev arkadaşları ve seyahat grupları için gider bölüşme ve borç sadeleştirme uygulamasıdır. Kullanıcı grup oluşturur, üye ekler, harcama girer; sistem net bakiyeleri hesaplar ve borçları en az sayıda transferle kapatmayı önerir.
Ayrıntılar: `docs/01_PRD.md` (gereksinimler) ve `docs/02_ARCHITECTURE.md` (mimari, ERD, API, ADR).

## Teknoloji Yığını
Python 3.11, FastAPI, SQLAlchemy, Pydantic, PostgreSQL, HTML/CSS/JavaScript (Jinja2 şablonları), Pytest, Ruff, Docker, GitHub Actions.

## Klasör Düzeni
```
src/
  main.py          # FastAPI uygulaması, /health
  config.py        # Ortam değişkenlerini okur (.env)
  database.py      # Bağlantı ve oturum yönetimi
  models.py        # SQLAlchemy modelleri
  schemas.py       # Pydantic istek/yanıt şemaları
  logic.py         # SAF iş mantığı fonksiyonları (veritabanına dokunmaz)
  routers/         # HTTP uç noktaları (ince katman)
  services/        # Veritabanı + iş mantığını birleştiren katman
  templates/       # Jinja2 HTML şablonları
  static/          # CSS ve JavaScript
tests/             # src/ yapısını yansıtan testler
docs/              # PRD, mimari, YZ günlüğü, test raporu
```
Katman akışı: **router → service → logic / veritabanı**. Router içine iş mantığı yazma.

## Değiştirilemez Kurallar
1. **Para her zaman kuruş cinsinden `int` olarak tutulur ve hesaplanır.** `float` ve `Decimal` ile para saklama, 150,75 TL = `15075`. Ekranda gösterirken TL'ye çevir.
2. **Bakiyelerin toplamı her zaman 0 olmalıdır.** Bu kuralı bozan kod kabul edilmez.
3. **Eşit bölüşmede kuruş artığı kaybolmaz:** 100,00 TL / 3 kişi = 3334 + 3333 + 3333 kuruş. Paylar toplamı harcama tutarına eşit olmalıdır.
4. Her yeni endpoint veya iş kuralı için `tests/` altında **en az bir test** yaz. Hata durumlarını da test et.
5. Gizli bilgileri (DB şifresi, anahtar) koda gömme, `.env` üzerinden oku. `.env` dosyasını asla commit'leme, örnek değerleri `.env.example` içine yaz.
6. Bu sürümde **kimlik doğrulama, çoklu para birimi, yüzde bölüşme, bildirim ve mobil uygulama YOKTUR.** (`docs/01_PRD.md` Kapsam Dışı). İstenmeden ekleme.
7. SQL'i string birleştirerek yazma, SQLAlchemy ORM / parametreli sorgu kullan.

## HTTP Hata Kodları
| Durum | Kod |
| :--- | :--- |
| Geçersiz veri (paylar toplamı uyuşmuyor, tutar ≤ 0, üye grupta değil) | `422` |
| Olmayan grup / harcama / üye | `404` |
| Borçtan fazla hesaplaşma kaydı gibi çelişkili işlem | `409` |
| Yeni kayıt oluşturuldu | `201` |

Hatalar anlamlı bir mesajla (`detail`) dönmeli, beklenmeyen hatalar loglanmalıdır.

## Kod Stili
- PEP 8, satır uzunluğu en fazla 100 karakter, Ruff ile kontrol edilir.
- Fonksiyonlara tip belirteçleri (type hints) ekle.
- Kod ve değişken adları İngilizce, kullanıcıya görünen metinler ve dokümanlar Türkçe.
- Küçük, tek işi yapan fonksiyonlar yaz. Saf fonksiyonları `logic.py` içinde tut.

## Her Değişiklikten Sonra Çalıştır
```bash
ruff check .
pytest
```
Bunlar geçmeden iş bitmiş sayılmaz. CI aynı komutları çalıştırır.

## Git Çalışma Düzeni
- `main` dalına doğrudan push yok. Her iş için `feature/...`, `docs/...` veya `fix/...` dalı aç, Pull Request ile birleştir.
- Commit mesajları: `feat:`, `fix:`, `test:`, `docs:`, `chore:`, `ci:` önekleriyle başlar. Örnek: `feat: add equal split with remainder distribution`.
- PR açıklamasında ilgili issue'yu belirt (`Closes #N`).
- Klasör sahipliği: `src/` ana kod (Backend), `tests/` ve `.github/` (Test/CI), `src/templates`, `src/static`, `docs/01`, `README.md` (Arayüz/Doküman).

## Emin Değilsen
Varsayım yapma, `docs/` altındaki belgelere bak. Çelişki varsa PRD ve mimari dokümanı esas al ve değişiklik önerisini PR açıklamasında yaz.
