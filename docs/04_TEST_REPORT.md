# Test ve Kalite Güvencesi Raporu

## Test Stratejisi
Uygulama para hesabı yaptığı için önceliğimiz hesapların kuruşu kuruşuna doğru olmasıdır. Testler üç grupta yazılmıştır:

- **Birim testleri:** `src/logic.py` içindeki saf fonksiyonları veritabanı ve HTTP olmadan dener. Kuruş artığının dağıtılması, bakiyelerin toplamının 0 olması ve borç sadeleştirme burada doğrulanır. Veritabanına yeniden bağlanma kodu da sahte (mock) nesnelerle test edilir.
- **Entegrasyon testleri:** API uç noktalarına istek atar; router, servis ve veritabanı katmanlarının birlikte çalıştığını doğrular. Her test, bellekte açılan temiz bir SQLite veritabanı kullanır.
- **Eşzamanlılık testi:** Gerçek PostgreSQL üzerinde aynı borç için 8 paralel ödeme gönderir. SQLite satır kilidini desteklemediği için PostgreSQL gerektirir.

| Dosya | Test sayısı | Neyi doğruluyor |
| :--- | :---: | :--- |
| `tests/test_logic.py` | 38 | Eşit/özel bölüşme, bakiye, sadeleştirme, ödeme kuralları |
| `tests/test_api_expenses.py` | 13 | Harcama ekleme, listeleme ve hatalı girişler |
| `tests/test_api_settlements.py` | 11 | Bakiye, transfer önerisi, ödeme kaydı |
| `tests/test_api_groups.py` | 8 | Grup ve üye işlemleri |
| `tests/test_database.py` | 4 | Veritabanı hazır değilken yeniden deneme, oturumun kapatılması |
| `tests/test_health.py` | 3 | `/health` ve veritabanı kapalıyken davranış |
| `tests/test_config.py` | 2 | Veritabanı adresinin doğru biçime çevrilmesi |
| `tests/test_web.py` | 1 | Ana sayfa ve JavaScript dosyasının sunulması |
| `tests/test_concurrency.py` | 1 | Aynı anda gelen ödemelerden yalnızca birinin kabul edilmesi |

Kritik kurallar ve testleri:

| Kural | Beklenen | Test |
| :--- | :--- | :--- |
| 100,00 TL / 3 kişi | 3334 + 3333 + 3333 kuruş | `test_split_equal_distributes_remainder_cents` |
| Paylar toplamı tutara eşit değil | `422` | `test_custom_split_sum_mismatch_is_422` |
| Tutar sıfır veya negatif | `422` | `test_non_positive_amount_is_422` |
| Ödeyen gruba üye değil | `422` | `test_payer_not_in_group_is_422` |
| Olmayan grup | `404` | `test_get_missing_group_is_404` |
| Borçtan fazla ödeme | `409` | `test_settlement_exceeding_debt_is_409` |
| Aynı borca 8 paralel ödeme | 1 istek `201`, 7 istek `409` | `test_parallel_settlements_accept_only_one` |
| Öneriler uygulanınca bakiyeler | Herkes 0 | `test_simplify_random_groups_always_settle_to_zero` |

Son test, 2-8 kişilik 300 rastgele grup üretir; bakiyelerin toplamının 0 olduğunu ve en fazla n-1 transfer önerildiğini de kontrol eder.

### Eşzamanlı ödeme hatası ve düzeltmesi
İlk sürümde ödeme eklenirken önce bakiye okunuyor, borcun aşılmadığı kontrol ediliyor, sonra kayıt yapılıyordu. Aynı anda gelen istekler aynı bakiyeyi gördüğü için aynı borca birden fazla ödeme kaydedilebiliyordu. Test, düzeltmeden önceki kodda başarısız oldu ve hatayı gösterdi.

Harcama ve ödeme eklenirken grup satırı artık `SELECT ... FOR UPDATE` ile kilitlenir; aynı gruptaki işlemler sırayla çalışır. Test, isteklerin kesin çakışması için kontrol ile kayıt arasına 0,2 saniyelik bekleme ekler.

## Çalıştırma Komutları
```bash
pip install -r requirements-dev.txt
ruff check .
pytest -v
```

Eşzamanlılık testi yalnızca `TEST_DATABASE_URL` ortam değişkeni bir PostgreSQL adresi gösteriyorsa çalışır, yoksa atlanır. CI'da bu değişken tanımlıdır.

Kod kapsamını ölçmek için:
```bash
pip install pytest-cov
pytest --cov=src --cov-report=term-missing
```

## Test Sonuçları
| Kontrol | Sonuç |
| :--- | :--- |
| Yazılan test | 81 |
| CI (GitHub Actions, Ubuntu, Python 3.12, PostgreSQL 16) | 81 geçti, 0 kaldı |
| Yerel (Windows, Python 3.14.4, PostgreSQL yok) | 80 geçti, 1 atlandı |
| Ruff | Hatasız (`All checks passed!`) |
| Kod kapsamı (satır) | %99 (`src/logic.py`, `src/services/` ve `src/database.py`: %100) |
| Tarih | 30.12.2026 |

CI çalıştırmaları: https://github.com/selenlk/hesap-kitap/actions/workflows/ci.yml

CI, `main` dalına yapılan her push'ta ve `main`'e açılan her Pull Request'te Ruff ve Pytest'i otomatik çalıştırır.

## Bilinen Kısıtlar

- Borç sadeleştirme `greedy` algoritmasını kullanır; küçük gruplar için pratik ve test
  edilmiş olsa da her durumda teorik olarak mümkün olan mutlak en az transfer sayısını
  garanti etmez.
- PostgreSQL eşzamanlılık testi yalnızca `TEST_DATABASE_URL` tanımlı olduğunda çalışır.
  PostgreSQL olmayan yerel ortamda test atlanır; CI'da PostgreSQL 16 servisi ile
  çalıştırılır.
- Uygulama MVP kapsamındaki kimlik doğrulama, çoklu para birimi, bildirim ve mobil
  uygulama özelliklerini içermez.
- Yerel testler SQLite kullanırken CI ve eşzamanlılık testi PostgreSQL kullanır.
  SQLAlchemy ve migration yapısı iki veritabanı davranışının temel farklarını
  minimize etse de platformlara özgü bütün davranışlar bu kapsamda doğrulanmamıştır.