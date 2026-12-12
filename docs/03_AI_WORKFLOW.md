# Yapay Zeka Kullanım ve Hata Günlüğü

Bu belge, Hesap Kitap projesinin geliştirilmesinde yapay zeka (YZ) araçlarının nasıl kullanıldığını, nerede hız kazandırdığını ve nerede hata yaptığını **gerçek olaylar üzerinden** kaydeder. Her hata vakasında YZ'nin çıktısı insan tarafından çalıştırılıp denetlenmiş, hatalar ancak bu denetimle yakalanmıştır.

## Kullanılan YZ Araçları

| Araç | Ne için kullanıldı |
| :--- | :--- |
| **Claude** (Anthropic, sohbet arayüzü) | Konu seçimi ve kapsam planı, PRD taslağı, iş mantığı (`src/logic.py`), veritabanı modelleri ve REST API, testler, Dockerfile, CI hattı, canlıya alma adımları, kod incelemesi ve proje denetimi |
| **GitHub Copilot** (VS Code, ajan modu) | Web arayüzü (`src/static/`), arayüz testi ve incelemeden çıkan düzeltmelerin uygulanması |
| **ChatGPT** | `docs/02_ARCHITECTURE.md` ilk taslağı (mimari diyagram, ERD, API tabloları, ADR'ler) |

Çalışma biçimi: YZ kod ve doküman üretir; üretilen her çıktı **yerelde çalıştırılır** (`ruff`, `pytest`, tarayıcıda elle deneme), ardından `feature/...` dalında Pull Request ile `main`'e alınır ve GitHub Actions'ta yeşil geçmesi beklenir. YZ asistanlarının projeyi doğru anlaması için kök dizindeki `AGENTS.md` dosyasına para birimi kuralı (kuruş cinsinden tam sayı), katman düzeni, hata kodları ve test zorunluluğu yazılmıştır. Copilot'un yaptığı commit'lerde `Co-authored-by: Copilot` satırı Git geçmişinde görünür.

**Nerede hız kazandık**

- **Tekrarlayan kod ve test iskeleti:** İş mantığı, API uç noktaları ve bunların testleri (CI'da 77 test) YZ ile kısa sürede üretildi; insan zamanı yazmaya değil doğrulamaya gitti.
- **Dokümantasyon:** PRD, Mermaid ERD ve ADR taslakları hızlıca çıkarıldı, sonra insan tarafından gözden geçirilip düzeltildi.
- **Ortam kurulumu ve canlıya alma:** Docker, CI, Render ve Neon kurulumu adım adım yönlendirmeyle ilerledi. Ücretsiz katman koşulları (Render'ın ücretsiz PostgreSQL'inin 30 günde dolması) güncel dokümantasyondan araştırılıp Neon'a geçme kararı verildi.
- **Bağımsız kod incelemesi:** Bir YZ aracının (Copilot) yazdığı arayüz kodu, başka bir YZ oturumunda (Claude) satır satır incelendi ve jsdom ile gerçek sunucuya karşı otomatik olarak çalıştırıldı.

## Başarılı Prompt Örnekleri

### 1. Bağlamı veren, kısıtları açık yazılmış arayüz prompt'u (Copilot, kısaltılmış)

```
Bu repoda FastAPI ile yazılmış "Hesap Kitap" adlı gider bölüşme uygulamasının backend'i
hazır. Önce AGENTS.md, docs/01_PRD.md ve docs/02_ARCHITECTURE.md dosyalarını oku.

GÖREV: Backend'i kullanan, tek sayfalık, sade ve mobil uyumlu bir web arayüzü ekle.
- npm veya yeni Python bağımlılığı EKLEME; düz HTML, CSS ve vanilla JavaScript.
- Mevcut API'nin, src/logic.py'nin ve mevcut testlerin davranışını DEĞİŞTİRME.
- PARA KURALI: API kuruş cinsinden tam sayı kullanır. Kullanıcının yazdığı TL tutarını
  float ile DEĞİL, metni ayrıştırarak tam sayı kuruşa çevir.
- API hatalarını (404, 409, 422) kırmızı uyarı kutusunda göster; kullanıcı metnini
  innerHTML ile basma (XSS), textContent kullan.
- Sonunda ruff check . ve pytest çalıştır; her komutu göstererek onay iste.
- main'e push yok, küçük anlamlı commit'ler at.
```

**Sonuç:** Arayüz (`index.html`, `style.css`, `app.js`), route testi ve README notu üç ayrı commit olarak geldi. Para dönüşümü `BigInt` ile yapıldı; `100,10`, `100.10` ve `0,5` değerleri doğru kuruşa (10010, 10010, 50) dönüştü. Grup adına yazılan `<b>` etiketi sayfada kod olarak çalışmadı, düz metin kaldı. **Neden işe yaradı:** Önce proje belgelerini okutan, neyin değiştirilmeyeceğini ve para kuralını açıkça söyleyen, komut onayı isteyen bir prompt, ajanın kapsamı taşırmasını ve kritik kuralı çiğnemesini engelledi.

### 2. YZ'den kendi işimizi denetlemesini istemek (Claude)

```
Tüm proje isterlerini ve şimdiye kadar yaptıklarımızı düşünüp kontrol eder misin,
yanlış yaptığımız bir şeyler varsa düzeltelim.
```

**Sonuç:** Asistan ödev notebook'unu baştan okuyup depoyu sıfırdan indirdi ve maddeleri tek tek karşılaştırdı. Bulgular arasında şunlar vardı: zorunlu başlıkların uyumu, `03/04` dosyalarının boş şablon olması, arayüz eksikliği, Dockerfile'ın hiç gerçek ortamda derlenmemiş olması ve **eşzamanlı ödeme yarışı riski**. Yarış riski sonradan gerçek bir hata olarak kanıtlandı (aşağıdaki vaka 5). **Neden işe yaradı:** Genel ve açık uçlu bir denetim isteği, tek tek sorulmayacak türden riskleri ortaya çıkardı; çıkan her bulgu doğrulanabilir bir işe dönüştürüldü.

### 3. İncelemeden çıkan somut düzeltmeleri aracıya geri vermek (Copilot, kısaltılmış)

```
Kod incelemesinden 3 küçük düzeltme çıktı, src/static/app.js içinde yap:
1. Ödeyen seçilmemişse isteği GÖNDERME, "Ödeyeni seçin." göster.
2. "Ödendi" düğmesi istek bitene kadar disabled olsun.
3. Yanıt JSON değilse (502/503, sunucu uyanıyor) teknik hata yerine anlaşılır
   Türkçe mesaj göster. Mevcut davranışı bozma.
Bitince ruff check . ve pytest çalıştır, tek commit at. Push etme.
```

**Sonuç:** Üç düzeltme tek commit'te (`fix: improve UI error handling and prevent double settlement clicks`) uygulandı; bu sefer `.venv` etkinleştirilerek `ruff` ve `pytest` gerçekten çalıştırıldı ve 76 test geçti. **Neden işe yaradı:** Numaralı, sınırlı ve doğrulama komutlarını da içeren bir görev, ajanın dağılmasını önledi.

## YZ Hataları ve İnsan Müdahalesi

### Vaka 1: Algoritma hakkında yanlış iddia (ChatGPT)

**Hata:** ChatGPT'nin yazdığı mimari dokümanda borç sadeleştirme algoritması için "kesin sonuçlu, minimum transfer sayısını bulan" ifadesi vardı. Oysa projede kullanılan açgözlü (greedy) yöntem en fazla *n−1* transfer garantisi verir, mutlak minimumu her durumda garanti etmez; mutlak minimum problemi hesaplama açısından zordur.
**Tespit:** Doküman, kodu yazan ayrı bir YZ oturumunda gözden geçirilirken algoritma tanımıyla çelişki fark edildi.
**Düzeltme:** İddia dürüstçe yeniden yazıldı, kararın gerekçesi ve sınırı **ADR-08** olarak eklendi ve `04_TEST_REPORT.md` içindeki Bilinen Kısıtlar'a işlendi. Testlerde ise garanti edilen özellik (en fazla *n−1* transfer ve uygulanınca herkesin sıfırlanması) 300 rastgele grup üzerinde doğrulanıyor.

### Vaka 2: Ödevin zorunlu başlıklarına uymayan doküman (ChatGPT)

**Hata:** Ödev, `02_ARCHITECTURE.md` için `## Sistem Mimarisi`, `## Veritabanı Şeması (ERD)`, `## API Özeti`, `## Mimari Kararlar (ADR)` başlıklarını birebir istiyor ve değerlendirme otomatik okunacak. Üretilen dosyada başlıklar numaralı ve farklı adlarla (`## 1. Sistem Mimarisi`, `## 2. Veritabanı Tasarımı (ERD)` gibi) yazılmıştı.
**Tespit:** Depo klonlanıp başlıklar `grep` ile şablonla karşılaştırıldı.
**Düzeltme:** Başlıklar şablonla birebir eşleştirildi.

### Vaka 3: Testlerde geçip canlıda çökecek sürücü hatası (Claude)

**Hata:** API kodu `postgresql://` adresiyle `psycopg2-binary` kullanacak şekilde yazılmıştı. Kurulan SQLAlchemy sürümü ise bu adresi varsayılan olarak başka bir sürücüyle (`psycopg` 3) arıyor. Testler SQLite ile çalıştığı için 75 test geçiyordu, ama Docker ve canlıda uygulama çökecekti.
**Tespit:** Testler SQLite'ta yeşilken, gerçek bir PostgreSQL 16 sunucusu kurulup aynı testler ve canlı bir sunucu ona karşı çalıştırıldı.
**Düzeltme:** `src/config.py` içine adresi `postgresql+psycopg2://` biçimine çeviren bir fonksiyon eklendi (`postgres://` ve `postgresql://` için) ve bunun için ayrı bir birim testi yazıldı. Ders: veritabanı farkı olan bir sistemi yalnızca farklı bir veritabanıyla test etmek yanıltıcı olabilir.

### Vaka 4: Çalıştırılmadan yazılan, işletim sistemine bağımlı test (Copilot)

**Hata:** Copilot arayüz testini yazdı ve commit'ledi; ancak terminalinde `ruff` ve `pytest` bulunamadığı için testleri hiç çalıştıramamıştı (Python sanal ortamı etkin değildi). Copilot bunu dürüstçe bildirdi, "geçti" demedi. Yazdığı test, JavaScript dosyasının içerik türünü `text/javascript` olarak bekliyordu; Windows'ta bu `application/javascript` olarak geldiği için test başarısız oldu.
**Tespit:** İnsan, sanal ortamı etkinleştirip `pytest` çalıştırdı: 75 test geçti, 1 test başarısız oldu.
**Düzeltme:** Kontrol platformdan bağımsız hale getirildi (`"javascript" in content-type`). Sonraki Copilot görevinde "ortam etkinken çalıştır" talimatı açıkça verildi ve komutlar bu kez çalıştı.

### Vaka 5: Eşzamanlı ödeme yarışı ve ilk testin yanıltması (Claude)

**Hata:** İlk API sürümünde bir ödeme kaydı şöyle işliyordu: bakiyeyi oku, ödemenin borcu aşmadığını doğrula, kaydet. İki istek aynı anda gelirse ikisi de "borç var" görüp geçebiliyordu. Bu risk, proje denetimi sırasında akıl yürütmeyle fark edildi (ortada bir hata raporu ya da başarısız test yoktu).
**Tespit ve kanıt:** Gerçek PostgreSQL'de 8 paralel ödemeyle test yazıldı. Düzeltmeden önce **8 isteğin 8'i de `201` döndü**, yani 100 TL'lik borca 800 TL ödeme kaydedildi. Ayrıca ilk yazılan test, düzeltme olmadan da **geçti**, çünkü yarış penceresi mikrosaniyelik olduğu için istekler gerçekten çakışmadı. Bu, testin yanlış güven verdiği bir vakaydı. Doğrulama ile kayıt arasına gerçek ağ/disk gecikmesini temsil eden kısa bir bekleme eklenince test, hatayı güvenilir biçimde yakaladı.
**Düzeltme:** Harcama ve ödeme eklerken grup satırı `SELECT ... FOR UPDATE` ile kilitleniyor; böylece aynı gruptaki işlemler sırayla çalışıyor. Düzeltmeden sonra aynı testte **tam olarak 1 istek `201`, 7 istek `409`** döndü ve test 20 ardışık çalıştırmada kararlıydı. Test, CI'daki PostgreSQL servisinde her push'ta çalışıyor. Ders: bir hatayı yakalamayan test, hatayı reproduce edene kadar test sayılmaz.

### Vaka 6: Test sayısını yanlış söylemek (Claude)

**Hata:** Asistan, iş mantığı testleri eklendikten sonra beklenen sonucun "42 passed" olacağını söyledi; gerçek sonuç 40'tı (38 yeni + 2 mevcut test).
**Tespit:** İnsan komutu çalıştırıp çıktıyı karşılaştırdı.
**Düzeltme:** Asistan sayımı düzeltti ve bundan sonraki sayıları kendi çalıştırdığı çıktıdan aldı. Küçük bir hata, ama YZ'nin "tahmin ettiği" bir sayıya güvenmemek gerektiğini gösterdi.

### Vaka 7: Birleştirmeden önce bağımsız inceleme (yazan: Copilot, inceleyen: Claude)

**Bulgu:** Copilot'un yazdığı arayüz birleştirilmeden önce bağımsız incelendi ve gerçek bir sunucuya karşı otomatik olarak çalıştırıldı. Arayüz temel senaryoda doğru çalışıyordu, ancak üç eksik çıktı: ödeyen seçilmediğinde anlamsız bir sunucu hatası ("Ödeyen üye 0 bu grubun üyesi değil"), "Ödendi" düğmesine çift tıklanınca gereksiz bir hata kutusu ve sunucu JSON olmayan yanıt verdiğinde (Render'ın ücretsiz katmanı uyanırken beklenen durum) teknik bir hata mesajı.
**Düzeltme:** Bulgular Copilot'a net bir görev olarak verilip uygulandı (bkz. Başarılı Prompt Örnekleri, 3).

### Vaka 8: Ücretsiz veritabanının sessizce dolması riski

**Bulgu:** İlk plan, uygulamayı ve PostgreSQL'i Render'ın ücretsiz katmanında yayınlamaktı. YZ asistanı bu plana başlamadan önce güncel dokümantasyonu aradı ve Render'ın ücretsiz PostgreSQL'inin oluşturulduktan 30 gün sonra sona erdiğini buldu; teslim sonrası değerlendirme sırasında canlı ürün çökebilirdi.
**Düzeltme:** Veritabanı, süre sınırı olmayan Neon ücretsiz planına taşındı; uygulama Render'da kaldı. Bağlantı adresi yalnızca Render'ın ortam değişkenlerinde tutuluyor, depoda yok.