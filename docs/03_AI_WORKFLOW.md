# Yapay Zeka Kullanım ve Hata Günlüğü

## Kullanılan YZ Araçları

Bu projede **GitHub Copilot** birincil YZ kodlama asistanı olarak kullanılmıştır. Copilot;
FastAPI endpoint katmanlarını, SQLAlchemy modellerini ve servisleri tasarlarken;
Python ve JavaScript testleri yazarken; hata düzeltmelerinde; CI/CD yapılandırmasının
oluşturulmasında; PR, dokümantasyon ve hata raporlarının hazırlanmasında yardımcı
olmuştur.

Ekip üyeleri GitHub Copilot'a ek olarak Claude ve ChatGPT'yi de kullanmıştır. Claude ve ChatGPT ağırlıklı olarak mimari/doküman taslakları ve hata analizi için, GitHub Copilot ise kod ve test yazımı için kullanılmıştır.

Proje kurulurken Copilot'a kökteki `AGENTS.md`, `docs/01_PRD.md` ve
`docs/02_ARCHITECTURE.md` dosyaları bağlam olarak verilmiş; üretilen kodların kuruş
tutarlılığı, HTTP hata kodları, katmanlı mimari ve test gereksinimleriyle uyumlu olması
istenmiştir.

## Başarılı Prompt Örnekleri

### Örnek 1: Eşit bölüşme ve kalan kuruş
**Prompt:** "Bir harcamayı eşit bölüştür; toplam tutar kuruş cinsinden tam sayı olsun.
Tutarı kişi sayısına bölerek kalanı dağıt ve payların toplamı harcama tutarıyla aynı
kalsın."

**Sonuç:** Copilot, bölüşme işlemini önce temel payı, sonra kalan kuruşu hesaplayacak
şekilde tasarlamaya yardımcı oldu. Üretilen yaklaşım `src/logic.py` içinde saf fonksiyona
dönüştürüldü ve `10000 / 3` işlemi için `3334 + 3333 + 3333` paylarını doğrulayan
testler `tests/test_logic.py` dosyasına eklendi.

### Örnek 2: Eşzamanlı ödeme kontrolü
**Prompt:** "Aynı borç için sekiz paralel ödeme isteği gelirse yalnızca birinin kabul
edilmesini sağla. Grup satırını kilitle, borç kontrolünü ve ödeme kaydını aynı işlemin
içinde tut."

**Sonuç:** YZ ile oluşturulan ilk taslak, bakiye kontrolünü işlem dışında yaptığı için
race condition riski taşıyordu. Bu bilgiyle `src/services/settlement_service.py` ve
ilişkili servisler PostgreSQL'de `SELECT ... FOR UPDATE` kullanacak şekilde düzeltilmiş;
gerçek PostgreSQL üzerinden sekiz paralel isteğin yalnızca birini kabul eden test
`tests/test_concurrency.py` dosyasına eklenmiştir.

### Örnek 3: Docker ve CI yapılandırması
**Prompt:** "Python 3.12, PostgreSQL 16, Ruff ve Pytest kullanan bir GitHub Actions
hattı oluştur; testler sırasında PostgreSQL hazır olana kadar bekle."

**Sonuç:** `.github/workflows/ci.yml` dosyasında PostgreSQL servis konteyneri, test
veritabanı adresi, bağımlılık kurulumu, Ruff lint ve Pytest adımları hazırlanmıştır.
Her `main` push'u ve Pull Request'te aynı kontroller otomatik çalışmaktadır.

## YZ Hataları ve İnsan Müdahalesi

### Vaka 1: Eşzamanlı ödemelerin aynı borcu tekrar kapatması
İlk uygulama taslağında ödeme tutarı, grup satırı kilitlenmeden önce ayrı bir bakiye
sorgusu ile kontrol ediliyordu. YZ tarafından üretilen bu yaklaşım tek istekler için
çalışsa da sekiz isteğin aynı anda gelmesi durumunda birden fazla ödeme kaydı
oluşturabiliyordu.

Sorun, `tests/test_concurrency.py` içindeki gerçek PostgreSQL paralel testinde
tespit edildi. İnsan incelemesi sonucunda borç kontrolü ve ödeme kaydı, kilitli grup
satırı üzerinden tek bir transaction içinde yapılacak şekilde düzeltildi. İstekler
artık kesin çakışmayla aynı borçtan yalnızca bir kez ödeme açabiliyor; diğerleri
`409 Conflict` döndürüyor.

### Vaka 2: Veritabanı başlatma hatalarında erken oturum açılması
Veritabanı henüz hazır olmadığı durumlarda uygulama oturumunu/engine'i doğrudan
açmaya çalışan bir taslak yeniden deneme desteği olmadan hataya düşebiliyordu.

İnsan müdahalesiyle veritabanı başlangıç süreci ölçülebilir hale getirildi;
başlatma işlemi tekrar denenecek, başarısız oturumlar kapatılacak ve bağlantı
hazırlığı testleri eklenecek şekilde `src/database.py` ile `tests/test_database.py`
düzeltilmiştir.
