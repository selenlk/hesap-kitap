# Hesap Kitap

[![CI](https://github.com/selenlk/hesap-kitap/actions/workflows/ci.yml/badge.svg)](https://github.com/selenlk/hesap-kitap/actions/workflows/ci.yml)

Ev arkadaşları ve seyahat grupları için **gider bölüşme ve borç sadeleştirme** uygulaması.

## Proje Özeti
Ortak harcamalar (market, fatura, kira, tatil masrafı) farklı kişiler tarafından ödenir ve kimin kime ne kadar borçlu olduğu çoğu zaman karışır. Hesap Kitap, harcamaları kaydeder, her üyenin net bakiyesini kuruş hassasiyetiyle hesaplar ve borçları **en az sayıda transferle** kapatmayı önerir.

**Öne çıkan özellikler**
- Grup oluşturma ve üye ekleme
- Eşit veya özel tutarlı harcama bölüşme (kuruş artığı kaybolmaz: 100,00 TL / 3 kişi = 33,34 + 33,33 + 33,33)
- Net bakiye hesabı (tüm bakiyelerin toplamı her zaman 0)
- Borç sadeleştirme önerisi ve ödeme kaydı
- Hatalı veri girişinde net hata mesajları (`422`, `404`, `409`)

> **Durum:** MVP canlıya alınmıştır ve test ortamında çalışmaktadır.

## Web Arayüzü
Uygulamayı çalıştırdıktan sonra `http://localhost:8000/` adresinden grup ve üyeleri
yönetebilir, harcama ekleyebilir ve bakiye/hesaplaşma önerilerini görüntüleyebilirsiniz.
Tutarları TL olarak (ör. `150,75` veya `150.75`) girin; arayüz API'ye kuruş cinsinden tam sayı
gönderir.

## Canlı Erişim
- **Canlı Uygulama:** https://hesap-kitap-elrm.onrender.com
- **Health Check:** https://hesap-kitap-elrm.onrender.com/health

> Ücretsiz bulut platformlarında uygulama bir süre kullanılmayınca uyku moduna geçebilir, ilk açılış 30-60 saniye sürebilir.

## Teknolojiler
Python 3.12 · FastAPI · SQLAlchemy · Pydantic · PostgreSQL · HTML/CSS/JavaScript · Pytest · Ruff · Docker · GitHub Actions

## Kurulum ve Çalıştırma

### Docker ile (önerilen)
```bash
cp .env.example .env
docker compose up --build
```
Uygulama `http://localhost:8000` adresinde açılır. Sistem durumu: `http://localhost:8000/health`

### Docker olmadan (geliştirme)
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn src.main:app --reload
```

## Testler ve Kod Kalitesi
```bash
ruff check .
pytest
```
Aynı komutlar her push ve Pull Request'te GitHub Actions ile otomatik çalışır.

## API Dokümantasyonu
Uygulama çalışırken etkileşimli API dokümanı: `http://localhost:8000/docs`
Uç noktaların özeti `docs/02_ARCHITECTURE.md` içindedir.

## Proje Yapısı
```
src/        Kaynak kodlar (API, iş mantığı, arayüz)
tests/      Birim ve entegrasyon testleri
docs/       PRD, mimari, YZ kullanım günlüğü, test raporu
AGENTS.md   YZ kodlama asistanı kuralları
```

## Dokümantasyon
- [Ürün Gereksinim Dokümanı](docs/01_PRD.md)
- [Sistem Mimarisi, ERD, API ve ADR](docs/02_ARCHITECTURE.md)
- [YZ Kullanım ve Hata Günlüğü](docs/03_AI_WORKFLOW.md)
- [Test Raporu](docs/04_TEST_REPORT.md)

## Ekip
| Ad Soyad | GitHub | Rol |
| :--- | :--- | :--- |
| Selen Ülke | [@selenlk](https://github.com/selenlk) | Backend, Algoritma, Veritabanı & Deploy |
| Berna İşlek | [@Bernaik](https://github.com/Bernaik) | Test, CI/CD & Kalite |
| Nimet Sude Aksoy | [@nimetsudeaksoy](https://github.com/nimetsudeaksoy) | Arayüz, Doküman & Demo |

## Lisans
Bu proje bir ders projesi olarak geliştirilmiştir.
