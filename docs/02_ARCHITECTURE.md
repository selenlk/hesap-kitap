# Sistem Mimarisi ve Tasarım

> **Proje:** Hesap Kitap - Ortak Gider Bölüşme ve Borç Sadeleştirme Uygulaması  
> **Sürüm:** MVP  
> **Mimari:** Katmanlı Mimari (Layered Architecture)

## Sistem Mimarisi

Hesap Kitap, kullanıcıların ortak harcamalarını kaydedebildiği, giderleri bölüştürebildiği ve borçlarını en az sayıda transferle kapatabildiği bir web uygulamasıdır.

Sistem üç temel katmandan oluşmaktadır:

- **Frontend:** Kullanıcıların uygulamayla etkileşim kurduğu web arayüzü.
- **Backend API:** İş kurallarının uygulandığı, hesaplamaların yapıldığı ve HTTP isteklerinin yönetildiği katman.
- **Database:** Grup, üye, harcama, harcama payı ve ödeme bilgilerinin saklandığı katman.

### Sistem mimarisi diyagramı

```mermaid
graph TD
    A[Kullanıcı / Tarayıcı] --> B[Frontend]
    B --> C[FastAPI Backend]

    C --> D[API Routes]
    D --> E[Service Layer]

    E --> F[Business Logic]
    E --> G[Database Layer]

    G --> H[(PostgreSQL)]

    F --> I[Bakiye Hesaplama]
    F --> J[Borç Sadeleştirme]

    C --> K[Health Check]
```

### Kullanılacak teknolojiler

| Katman | Teknoloji | Açıklama |
|---|---|---|
| Backend | Python | Sunucu tarafı programlama |
| API Framework | FastAPI | REST API geliştirme |
| Frontend | HTML, CSS, JavaScript | Kullanıcı arayüzü |
| Database | PostgreSQL | İlişkisel veritabanı |
| ORM | SQLAlchemy | Veritabanı işlemleri |
| Validation | Pydantic | Gelen verilerin doğrulanması |
| Testing | Pytest | Otomatik testler |
| Container | Docker | Uygulamanın paketlenmesi |
| CI/CD | GitHub Actions | Otomatik test ve kontrol süreçleri |

## Veritabanı Şeması (ERD)

Uygulamanın verileri ilişkisel veritabanında saklanacaktır.

### Veritabanı tabloları

**1. groups**

Oluşturulan grupları tutar.

- id (PK)
- name
- description
- created_at

**2. members**

Gruplara eklenen üyeleri tutar.

- id (PK)
- group_id (FK)
- name
- created_at

**3. expenses**

Grup içerisinde yapılan harcamaları tutar.

- id (PK)
- group_id (FK)
- paid_by (FK → members.id)
- description
- amount_cents
- expense_date
- created_at

**4. expense_shares**

Harcamaların üyeler arasındaki dağılımını tutar.

- id (PK)
- expense_id (FK)
- member_id (FK)
- share_amount_cents

**5. settlements**

Üyeler arasındaki borç ödemelerini tutar.

- id (PK)
- group_id (FK)
- from_member_id (FK → members.id)
- to_member_id (FK → members.id)
- amount_cents
- created_at

### ERD diyagramı

```mermaid
erDiagram
    GROUPS ||--o{ MEMBERS : contains
    GROUPS ||--o{ EXPENSES : has
    GROUPS ||--o{ SETTLEMENTS : records

    MEMBERS ||--o{ EXPENSES : pays
    EXPENSES ||--|{ EXPENSE_SHARES : contains
    MEMBERS ||--o{ EXPENSE_SHARES : owes

    MEMBERS ||--o{ SETTLEMENTS : pays
    MEMBERS ||--o{ SETTLEMENTS : receives

    GROUPS {
        int id PK
        string name
        string description
        datetime created_at
    }

    MEMBERS {
        int id PK
        int group_id FK
        string name
        datetime created_at
    }

    EXPENSES {
        int id PK
        int group_id FK
        int paid_by FK
        string description
        int amount_cents
        date expense_date
        datetime created_at
    }

    EXPENSE_SHARES {
        int id PK
        int expense_id FK
        int member_id FK
        int share_amount_cents
    }

    SETTLEMENTS {
        int id PK
        int group_id FK
        int from_member_id FK
        int to_member_id FK
        int amount_cents
        datetime created_at
    }
```

### Veritabanı tasarım kararları

- Para değerleri kayan noktalı sayı yerine kuruş cinsinden tam sayı olarak saklanacaktır.
- Bir grubun birden fazla üyesi olabilir.
- Bir grubun birden fazla harcaması olabilir.
- Her harcama için birden fazla harcama payı oluşturulabilir.
- Bir üye birden fazla harcama yapabilir veya birden fazla harcamaya katılabilir.
- Hesaplaşma kayıtlarında ödemeyi yapan ve ödemeyi alan üyeler ayrı ayrı tutulacaktır.
- Harcama paylarının toplamı, ilgili harcamanın toplam tutarına eşit olmalıdır.

## API Özeti

Backend tarafında REST API mimarisi kullanılacaktır.

API, FastAPI ile geliştirilecek ve JSON formatında veri alışverişi yapacaktır.

### 3.1 Sistem kontrolü

| Method | Endpoint | Açıklama |
|---|---|---|
| GET | /health | Sistem ve veritabanı bağlantı durumunu kontrol eder. |

### 3.2 Grup işlemleri

| Method | Endpoint | Açıklama |
|---|---|---|
| POST | /groups | Yeni grup oluşturur. |
| GET | /groups | Grupları listeler. |
| GET | /groups/{group_id} | Grup detaylarını getirir. |

### 3.3 Üye işlemleri

| Method | Endpoint | Açıklama |
|---|---|---|
| POST | /groups/{group_id}/members | Gruba üye ekler. |
| GET | /groups/{group_id}/members | Grup üyelerini listeler. |

### 3.4 Harcama işlemleri

| Method | Endpoint | Açıklama |
|---|---|---|
| POST | /groups/{group_id}/expenses | Yeni harcama ekler. |
| GET | /groups/{group_id}/expenses | Grup harcamalarını listeler. |
| GET | /expenses/{expense_id} | Harcama detaylarını getirir. |
| PATCH | /expenses/{expense_id} | Harcamayı günceller. *(Opsiyonel, zaman kalırsa)* |
| DELETE | /expenses/{expense_id} | Harcamayı siler. *(Opsiyonel, zaman kalırsa)* |

### 3.5 Bakiye ve hesaplaşma işlemleri

| Method | Endpoint | Açıklama |
|---|---|---|
| GET | /groups/{group_id}/balances | Üyelerin net bakiyelerini getirir. |
| GET | /groups/{group_id}/settlements/suggest | Borç sadeleştirme önerilerini getirir. |
| POST | /groups/{group_id}/settlements | Ödeme kaydı oluşturur. |
| GET | /groups/{group_id}/settlements | Hesaplaşma kayıtlarını listeler. |

### API doğrulama kuralları

- Sıfır veya negatif tutarlar kabul edilmeyecektir.
- Ödeyen kişi ilgili grubun üyesi olmalıdır.
- Harcamaya katılan kişiler ilgili grubun üyeleri olmalıdır.
- Özel payların toplamı harcama tutarına eşit olmalıdır.
- Borçtan fazla ödeme kaydı oluşturulamayacaktır.
- Olmayan grup ve harcamalar için uygun hata yanıtı döndürülecektir.

## Temel İş Mantığı

### 4.1 Para hesaplama

Para değerleri kuruş cinsinden tam sayı olarak tutulacaktır.

Örneğin:

300,00 TL = 30000 kuruş

Bu yöntem kayan noktalı sayıların neden olabileceği hassasiyet problemlerini önler.

### 4.2 Eşit bölüştürme

Bir harcama eşit olarak bölüştürüldüğünde toplam tutar kişi sayısına bölünür.

Kalan kuruşlar üyeler arasında dağıtılır.

Örnek:

100,00 TL / 3 kişi

- Birinci kişi: 33,34 TL
- İkinci kişi: 33,33 TL
- Üçüncü kişi: 33,33 TL

Toplam her zaman 100,00 TL olacaktır.

### 4.3 Net bakiye hesaplama

Her üyenin net bakiyesi şu şekilde hesaplanacaktır:

**Net Bakiye = Ödenen Harcamalar - Kişisel Harcama Payları + Yapılan Ödemeler - Alınan Ödemeler**

- Pozitif bakiye: Üye alacaklıdır.
- Negatif bakiye: Üye borçludur.
- Sıfır bakiye: Üyenin borcu veya alacağı yoktur.

Bir gruptaki bütün üyelerin net bakiyelerinin toplamı her zaman sıfır olmalıdır.

### 4.4 Borç sadeleştirme

Borç sadeleştirme algoritması, üyelerin net bakiyelerini kullanarak borçların mümkün olan en az sayıda transferle kapatılmasını sağlayacaktır.

Algoritma:

1. Alacaklı ve borçlu üyeler belirlenir.
2. Borçlu ve alacaklı listeleri oluşturulur.
3. Borçların ve alacakların eşleştirilmesi yapılır.
4. Önerilen transferler oluşturulur.
5. Bütün bakiyelerin sıfırlanması kontrol edilir.

MVP'de açgözlü (greedy) yöntem kullanılacaktır: her adımda en çok borçlu olan ile en çok alacaklı olan eşleştirilir. Bu yöntem *n* kişilik bir grupta en fazla *n−1* transfer üretir ve küçük gruplarda pratikte çok iyi sonuç verir; ancak her durumda mutlak minimum transfer sayısını garanti etmez (mutlak minimum problemi hesaplama açısından zordur). Bu sınırlama Bilinen Kısıtlar bölümünde (`docs/04_TEST_REPORT.md`) belirtilecektir.

### 4.5 Ödeme kaydı

Bir üye borcunu ödediğinde hesaplaşma kaydı oluşturulur.

Ödeme tutarı mevcut borçtan fazla olamaz.

Başarılı ödeme sonrasında ilgili üyelerin net bakiyeleri yeniden hesaplanır.

## Mimari Kararlar (ADR)

### ADR-01: FastAPI Kullanılması

- **Bağlam:** Projede Python tabanlı bir backend geliştirilmesi gerekmektedir.
- **Karar:** Backend framework olarak FastAPI kullanılacaktır.
- **Gerekçe:** Hızlı API geliştirme, otomatik API dokümantasyonu ve Pydantic entegrasyonu sağlaması.

### ADR-02: PostgreSQL Kullanılması

- **Bağlam:** Grup, üye, harcama ve ödeme kayıtları ilişkisel verilere sahiptir.
- **Karar:** Veritabanı olarak PostgreSQL kullanılacaktır.
- **Gerekçe:** İlişkisel veri yönetimi, veri tutarlılığı ve transaction desteği sağlaması.

### ADR-03: Para Değerlerinin Kuruş Cinsinden Saklanması

- **Bağlam:** Ondalıklı sayılarla para hesaplamalarında yuvarlama hataları oluşabilir.
- **Karar:** Para değerleri kuruş cinsinden integer olarak saklanacaktır.
- **Gerekçe:** Hassas ve tutarlı para hesaplamaları yapılabilmesi.

### ADR-04: SQLAlchemy Kullanılması

- **Bağlam:** Backend ile PostgreSQL arasında veri erişiminin yönetilmesi gerekmektedir.
- **Karar:** ORM olarak SQLAlchemy kullanılacaktır.
- **Gerekçe:** Veritabanı işlemlerinin Python nesneleri üzerinden yönetilebilmesi ve kodun sürdürülebilirliğinin artırılması.

### ADR-05: Docker Kullanılması

- **Bağlam:** Uygulamanın farklı bilgisayarlarda aynı ortamda çalışması gerekmektedir.
- **Karar:** Uygulama Docker kullanılarak paketlenecektir.
- **Gerekçe:** Ortam farklılıklarının azaltılması ve dağıtımın kolaylaştırılması.

### ADR-06: GitHub Actions ile CI/CD

- **Bağlam:** Kod değişikliklerinin otomatik kontrol edilmesi gerekmektedir.
- **Karar:** CI/CD süreçlerinde GitHub Actions kullanılacaktır.
- **Gerekçe:** Kod GitHub'a gönderildiğinde testlerin ve temel kontrollerin otomatik çalıştırılması.

### ADR-07: Kimlik Doğrulamanın MVP Dışında Tutulması

- **Bağlam:** Projenin geliştirme süresi 4-5 hafta ile sınırlandırılmıştır.
- **Karar:** İlk sürümde kullanıcı girişi ve şifre sistemi bulunmayacaktır.
- **Gerekçe:** Geliştirme süresinin temel gider bölüşme özelliklerine ayrılması.

### ADR-08: Borç Sadeleştirmede Açgözlü (Greedy) Algoritma

- **Bağlam:** Mutlak minimum transfer sayısını bulmak hesaplama açısından zor bir problemdir ve MVP süresi kısıtlıdır.
- **Karar:** En çok borçlu ile en çok alacaklıyı eşleştiren açgözlü algoritma kullanılacaktır.
- **Gerekçe:** Basit, test edilmesi kolay ve *n* kişilik grupta en fazla *n−1* transfer garantisi veriyor; küçük gruplar için yeterlidir.

## Hata Yönetimi

API yanıtlarında uygun HTTP durum kodları kullanılacaktır.

| HTTP Durum Kodu | Açıklama |
|---|---|
| 200 OK | İşlem başarılı. |
| 201 Created | Yeni kayıt oluşturuldu. |
| 204 No Content | Silme işlemi başarılı. |
| 404 Not Found | İstenen kaynak bulunamadı. |
| 409 Conflict | İşlem mevcut veriyle çelişiyor. |
| 422 Unprocessable Entity | Girilen veriler geçersiz. |
| 500 Internal Server Error | Beklenmeyen sunucu hatası. |

Uygulamada temel hata loglama mekanizması bulunacaktır.

## Dağıtım ve CI/CD

Uygulama Docker kullanılarak paketlenecektir.

GitHub Actions ile otomatik iş akışı oluşturulacaktır.

Planlanan süreç:

1. Geliştirici kod değişikliğini GitHub'a gönderir.
2. GitHub Actions tetiklenir.
3. Gerekli bağımlılıklar yüklenir.
4. Otomatik testler çalıştırılır.
5. Testler başarılıysa sonraki dağıtım adımlarına geçilir.

Uygulama uygun bir platformda canlıya alınacaktır.

## Güvenlik ve Kapsam Sınırları

MVP sürümünde kullanıcı üyeliği ve kimlik doğrulama bulunmayacaktır.

Ancak:
- Gelen veriler doğrulanacaktır.
- Veritabanı işlemlerinde parametreli sorgular ve ORM kullanılacaktır.
- Hassas yapılandırma bilgileri `.env` dosyasında tutulacaktır.
- `.env` dosyası GitHub'a gönderilmeyecektir.
- Hatalı ve tutarsız veri girişleri engellenecektir.

PRD'de belirtilen kapsam dışı özellikler bu sürümde geliştirilmeyecektir.
