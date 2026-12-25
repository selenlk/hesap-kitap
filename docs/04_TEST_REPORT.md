# Test ve Kalite Güvencesi Raporu

## Test Stratejisi
Uygulama para hesabı yaptığı için önceliğimiz hesapların kuruşu kuruşuna doğru olmasıdır. Testler iki seviyede yazılmıştır:

- **Birim testleri:** `src/logic.py` içindeki saf fonksiyonları veritabanı ve HTTP olmadan dener. Kuruş artığının dağıtılması, bakiyelerin toplamının 0 olması ve borç sadeleştirme burada doğrulanır.
- **Entegrasyon testleri:** API uç noktalarına gerçek istek atar; router, servis ve veritabanı katmanlarının birlikte çalıştığını doğrular. Her test, bellekte açılan temiz bir SQLite veritabanı kullanır.

| Dosya | Test sayısı | Neyi doğruluyor |
| :--- | :---: | :--- |
| `tests/test_logic.py` | 38 | Eşit/özel bölüşme, bakiye, sadeleştirme, ödeme kuralları |
| `tests/test_api_expenses.py` | 13 | Harcama ekleme, listeleme ve hatalı girişler |
| `tests/test_api_settlements.py` | 11 | Bakiye, transfer önerisi, ödeme kaydı |
| `tests/test_api_groups.py` | 8 | Grup ve üye işlemleri |
| `tests/test_health.py` | 3 | `/health` ve veritabanı kapalıyken davranış |
| `tests/test_config.py` | 2 | Veritabanı adresinin doğru biçime çevrilmesi |
| `tests/test_web.py` | 1 | Ana sayfa ve JavaScript dosyasının sunulması |

Kritik kurallar ve testleri:

| Kural | Beklenen | Test |
| :--- | :--- | :--- |
| 100,00 TL / 3 kişi | 3334 + 3333 + 3333 kuruş | `test_split_equal_distributes_remainder_cents` |
| Paylar toplamı tutara eşit değil | `422` | `test_custom_split_sum_mismatch_is_422` |
| Tutar sıfır veya negatif | `422` | `test_non_positive_amount_is_422` |
| Ödeyen gruba üye değil | `422` | `test_payer_not_in_group_is_422` |
| Olmayan grup | `404` | `test_get_missing_group_is_404` |
| Borçtan fazla ödeme | `409` | `test_settlement_exceeding_debt_is_409` |
| Öneriler uygulanınca bakiyeler | Herkes 0 | `test_simplify_random_groups_always_settle_to_zero` |

Son test, 2-8 kişilik 300 rastgele grup üretir; bakiyelerin toplamının 0 olduğunu ve en fazla n-1 transfer önerildiğini de kontrol eder.

## Çalıştırma Komutları
```bash
pip install -r requirements-dev.txt
ruff check .
pytest -v
```

Kod kapsamını ölçmek için:
```bash
pip install pytest-cov
pytest --cov=src --cov-report=term-missing
```

## Test Sonuçları
| Kontrol | Sonuç |
| :--- | :--- |
| Yazılan test | 76 |
| Geçen / kalan | 76 / 0 |
| Ruff | Hatasız (`All checks passed!`) |
| Kod kapsamı (satır) | %96 (`src/logic.py`: %100) |
| Yerel ortam | Windows, Python 3.13.3, pytest 9.2.0 (25.12.2026) |
| CI | GitHub Actions, Ubuntu, Python 3.12: başarılı |

`main` dalının CI çalıştırması: https://github.com/selenlk/hesap-kitap/actions/runs/48969312536

CI, `main` dalına yapılan her push'ta ve `main`'e açılan her Pull Request'te Ruff ve Pytest'i otomatik çalıştırır.

## Bilinen Kısıtlar
- **Veritabanı farkı:** Otomatik testler SQLite ile çalışır, canlı ortam ise PostgreSQL kullanır. CI'a PostgreSQL ile çalışan testler eklenmelidir.
- **Eşzamanlı ödemeler:** Aynı borç için aynı anda gelen iki ödeme isteği otomatik testlerde denenmemektedir. Bakiye kontrolü ile kayıt arasında kilit olmadığından fazla ödeme kaydedilme riski vardır.
- **Arayüz:** Yalnızca sayfanın ve JavaScript dosyasının açıldığı test edilir. Düğme ve formlar için tarayıcı testi (ör. Playwright) yoktur.
- **Bağlantı denemeleri:** `src/database.py` içindeki yeniden bağlanma kodu testlerle kapsanmamaktadır.
- **Sadeleştirme:** Açgözlü (greedy) yöntem en fazla n-1 transfer üretir, ancak her durumda mutlak en az transfer sayısını garanti etmez (bkz. `docs/02_ARCHITECTURE.md`, ADR-08).
- **Yük testi:** Çok sayıda kullanıcı veya kayıtla performans ölçülmemiştir.