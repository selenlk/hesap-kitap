# Ürün Gereksinim Dokümanı (PRD)

> **Proje:** Hesap Kitap - Ortak Gider Bölüşme ve Borç Sadeleştirme Uygulaması
> **Sürüm:** MVP (4-5 hafta)

## Problem

Birlikte yaşayan veya seyahat eden insanlar (ev arkadaşları, yurt odası, tatil grupları) market, fatura, kira gibi ortak harcamaları farklı kişiler öder. Bu harcamalar genellikle not defterinde, mesaj gruplarında veya hafızada tutulur ve şu sorunlara yol açar:

- Kimin kime ne kadar borçlu olduğu **net değildir**, hesaplar sık sık tutmaz.
- Harcamalar eşit bölünmediğinde (örneğin biri evde olmadığı için bir faturaya katılmıyorsa) hesap karmaşıklaşır.
- Herkes herkese ayrı ayrı borç gönderir; gereğinden **çok sayıda transfer** yapılır.
- Kuruş yuvarlama hataları yüzünden toplamlar uyuşmaz.

**Çözüm:** Harcamaları kaydeden, her kişinin net bakiyesini doğru hesaplayan ve borçları **mümkün olan en az sayıda transferle** kapatmayı öneren bir web uygulaması.

## Hedef Kitle

### Birincil kullanıcılar
- **Ev/yurt arkadaşları:** Ortak market, fatura ve kira harcamalarını bölüşen üniversite öğrencileri.
- **Seyahat grupları:** Tatil masraflarını (konaklama, yemek, ulaşım) bölüşen arkadaş grupları.

### Kullanıcı özellikleri
- Teknik bilgisi düşük, hızlı ve basit arayüz bekleyen kullanıcılar.
- Genellikle 2-8 kişilik küçük gruplar.
- Mobil tarayıcıdan da kullanabilmek isterler (duyarlı arayüz).

## Kullanıcı Hikayeleri

### Grup ve üye yönetimi
- **US-01:** Bir kullanıcı olarak, yeni bir grup oluşturmak istiyorum; böylece ortak harcamalarımızı tek yerde takip ederim.
- **US-02:** Bir kullanıcı olarak, gruba üye eklemek istiyorum; böylece harcamalar doğru kişilere bölünür.

### Harcama kaydı
- **US-03:** Bir kullanıcı olarak, bir harcamayı kimin ödediğini ve tutarını girmek istiyorum; böylece kayıt altında olur.
- **US-04:** Bir kullanıcı olarak, harcamayı seçtiğim üyeler arasında **eşit** bölüştürmek istiyorum; böylece manuel hesap yapmam gerekmez.
- **US-05:** Bir kullanıcı olarak, harcamayı üyelere **özel tutarlarla** bölüştürmek istiyorum; böylece herkesin payı farklı olduğunda da doğru hesap çıkar.
- **US-06:** Bir kullanıcı olarak, hatalı girilmiş bir harcamanın reddedilmesini istiyorum (örneğin paylar toplamı tutara eşit değilse); böylece tutarsız veri oluşmaz.

### Bakiye ve hesaplaşma
- **US-07:** Bir kullanıcı olarak, her üyenin net bakiyesini (alacaklı/borçlu) görmek istiyorum; böylece durumu bilirim.
- **US-08:** Bir kullanıcı olarak, borçları en az sayıda transferle kapatmanın önerisini görmek istiyorum; böylece gereksiz ödeme yapmam.
- **US-09:** Bir kullanıcı olarak, bir ödemeyi "ödendi" olarak işaretlemek istiyorum; böylece bakiyeler güncellenir.
- **US-10:** Bir kullanıcı olarak, bir borçtan fazla tutarda ödeme kaydının reddedilmesini istiyorum; böylece hatalı kayıt oluşmaz.

## MVP Kapsamı

4-5 haftada canlıya alınacak temel özellikler:

1. Grup oluşturma ve üye ekleme.
2. Harcama ekleme (ödeyen, tutar, açıklama, tarih).
3. **Eşit** ve **özel tutarlı** bölüşme.
4. Para değerlerinin **kuruş cinsinden tam sayı** olarak tutulması ve kuruş artıklarının doğru dağıtılması (örn. 100,00 TL / 3 kişi = 33,34 + 33,33 + 33,33).
5. Net bakiye hesabı (tüm bakiyelerin toplamı her zaman 0).
6. Borç sadeleştirme: en az sayıda transferle hesabı kapatma önerisi.
7. Ödeme (hesaplaşma) kaydı ve bakiyenin güncellenmesi.
8. Basit, duyarlı web arayüzü.
9. `/health` uç noktası ve temel hata loglaması.
10. Docker ile paketleme, CI/CD hattı ve canlıya alma.

### Kabul kriterleri (çekirdek iş kuralları)
| Kural | Beklenen davranış |
| :--- | :--- |
| Özel paylar toplamı harcama tutarına eşit değil | `422 Unprocessable Entity` |
| Tutar sıfır veya negatif | `422 Unprocessable Entity` |
| Ödeyen veya pay sahibi gruba üye değil | `422 Unprocessable Entity` |
| Olmayan grup veya harcama | `404 Not Found` |
| Borçtan fazla tutarda hesaplaşma kaydı | `409 Conflict` |
| Herhangi bir durumda bakiyelerin toplamı | Her zaman `0` |
| Sadeleştirme önerileri uygulandığında | Tüm bakiyeler `0` olur |

## Kapsam Dışı

Bu sürümde bilinçli olarak **yapılmayacak** özellikler:

- Kullanıcı üyeliği, giriş (login) ve şifre sistemi
- Çoklu para birimi ve kur çevirisi
- Yüzdeye göre bölüşme
- Gerçek ödeme/para transferi entegrasyonu
- E-posta, SMS veya anlık bildirimler
- Fiş/fatura fotoğrafı yükleme ve OCR
- Mobil uygulama (iOS/Android)
- Harcama kategorileri ve grafik raporlar
