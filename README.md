# Yan Yana

Yan Yana, deprem öncesinde bina ve hane bilgilerini kaydetmeye; deprem tatbikatı sırasında sakinlerden durum bildirimi toplamaya ve bina içindeki komşu gözlemlerini paylaşmaya yönelik bir prototiptir. Android uygulaması Flutter ile, yerel demo servisi FastAPI ve SQLite ile geliştirilmiştir.

## Proje yapısı

- `mobile/` — Flutter Android uygulaması
- `backend/` — FastAPI demo servisi
- `algorithm/` — bildirimleri birleştirme ve öncelik sıralama çalışmaları
- `docs/` — mimari, veri ve API notları
- `data/` — yerel demo verileri ve SQLite veritabanı
- `shared/fixtures/` — ortak örnek veriler

## Gereksinimler

- Flutter SDK ve Android SDK
- Android emülatörü veya USB hata ayıklaması açık Android cihaz
- Python 3.10 veya üzeri

Android SDK lisansları henüz kabul edilmediyse `flutter doctor --android-licenses` komutunu çalıştırın.

## Hızlı demo: 3 adım

1. Depo kökünde `run_backend_demo.bat` dosyasını çalıştırın ve sunucu penceresini açık tutun.
2. `mobile/` klasöründe `flutter pub get` ardından `flutter run` çalıştırın. Emülatör varsayılan backend adresini kullanır.
3. Uygulamada yönetici olarak bir bina ve daire kodları oluşturun; başka bir emülatör/telefonla bir koda katılıp tatbikat başlatın. Komşu gözlemlerini görmek için tatbikat sırasında dairedeki kişi satırını açın.

## Yerel demo

### 1. Backend’i başlatın

Depoyu başka bilgisayara aldıktan sonra depo kökünde PowerShell açın. Python 3.10+ kurulu olmalı. İlk kurulumda sanal ortamı ve servis paketlerini hazırlayın:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Kurulumdan sonra `run_backend_demo.bat` dosyasını çalıştırın. Script varsa depo içindeki `.venv` Python’unu kullanır. Alternatif olarak depo kökünde şu komutla başlatabilirsiniz:

```powershell
python -m uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000
```

Demo sırasında sunucu penceresini açık tutun. Servisin durumu `http://127.0.0.1:8000/health`, API belgeleri `http://127.0.0.1:8000/docs` adresindedir. Backend kodu güncellendikten sonra sunucuyu kapatıp yeniden başlatın.

SQLite veritabanı varsayılan olarak `data/bina_karti_demo.sqlite3` konumuna yazılır. Sunucuyu çalıştıran bilgisayar bu veritabanının sahibidir.

### 2. Emülatörde çalıştırın

Backend çalışırken ikinci bir terminal açın:

```powershell
Set-Location mobile
flutter pub get
flutter run
```

Android emülatöründe uygulama varsayılan olarak bilgisayarın backend’ine `http://10.0.2.2:8000` üzerinden ulaşır.

### 3. Gerçek Android telefonda çalıştırın

Telefonu ve backend’i çalıştıran bilgisayarı aynı Wi-Fi ağına bağlayın. Bilgisayarın yerel IPv4 adresini bulun (`ipconfig`), sonra APK’yı bu adresle üretin:

```powershell
Set-Location mobile
flutter build apk --release --dart-define=API_BASE_URL=http://192.168.1.10:8000
```

`192.168.1.10` yerine bilgisayarınızın yerel adresini yazın. APK `build/app/outputs/flutter-apk/app-release.apk` altında oluşur. Windows güvenlik duvarı sorarsa özel ağlarda Python erişimine izin verin. Telefon backend’i göremezse önce sunucunun açık olduğunu, iki cihazın aynı Wi-Fi’da bulunduğunu ve IP adresinin değişmediğini kontrol edin.

## Demo akışları

- Yönetici yeni bina ekleyebilir; her kat için daireler ve benzersiz sekiz karakterli katılım kodları oluşturulur.
- Yönetici ekranı bu uygulamada daha önce kaydedilmiş binaları listeler. Var olan binaya giriş, yeni bina oluşturma işleminden ayrıdır. Bina kimlikleri uygulamanın yerel ayarlarında tutulur.
- Sakin daire koduyla binaya katılabilir. Sunucuya aynı daireden farklı telefonlarla katılan kişiler ayrı sakin kayıtları olarak görünür.
- Yönetici deprem tatbikatı başlatıp bitirebilir. Uygulama açıkken katılımcılar deprem olaylarını yaklaşık üç saniyede bir kontrol eder.
- Sakin `Güvendeyim`, `Yardıma ihtiyacım var` veya `Binada değilim` durumlarından birini gönderebilir; aile üyeleri için de durum bildirebilir.
- Komşu bir kişiyi gördüğünde `seen` (muhtemelen güvende), görmediğinde `not_seen` gözlemini gönderebilir. Gözlemler aktif olay boyunca sunucuda saklanır ve bina durum ekranındaki düzenli yenilemelerde korunur. Bu gözlem, kişinin kendi “güvendeyim” bildirimini değiştirmez.
- Yönetici katılım kodlarını ve katılan daireleri izleyebilir. Katılım sayısı kat ve daire numarası birlikte eşleştirilerek güncellenir.
- Harita ekranı kayıt ve yoklama sayılarını API’den alır.

## Git’ten başka bilgisayarda çalıştırma

Git deposu kaynak kodu taşır; yerel kurulum dosyalarını ve demo verisini taşımaz. Yeni bilgisayarda:

1. Depoyu klonlayın ve depo kökünde Python sanal ortamını kurup `requirements.txt` paketlerini yükleyin (komutlar “Backend’i başlatın” bölümündedir).
2. `run_backend_demo.bat` ile API’yi çalıştırın. İlk çalıştırmada boş `data/bina_karti_demo.sqlite3` otomatik oluşturulur.
3. Android Studio’da `mobile/` klasörünü açın veya terminalde `flutter pub get` ve `flutter run` çalıştırın. Android SDK yolu bu bilgisayara özel; Flutter/Android Studio yerel ayarları yeniden oluşturur.

Git’e eklenmeyenler: SQLite dosyası (`data/*.sqlite*`), APK’lar, Flutter build klasörleri, `.env` ve Android’in yerel SDK ayarları. Bu yüzden yeni bilgisayarda bina, daire ve katılım verileri boş başlayacaktır. Aynı sentetik demo verisini taşımak gerekiyorsa backend’i iki bilgisayarda da kapatın ve `data/bina_karti_demo.sqlite3` dosyasını güvenli şekilde kopyalayın; gerçek kişisel veriyi Git’e veya herkese açık depoya koymayın.

Emülatörde `10.0.2.2:8000` kullanılır. Gerçek telefonda APK’yı **backend’i çalıştıran bilgisayarın** yerel IP’siyle yeniden derleyin; başka bilgisayara taşınmış mevcut APK eski bilgisayarın IP’sine bağlı kalabilir. Telefon ile sunucu aynı Wi-Fi’da olmalı ve güvenlik duvarı özel ağ erişimini engellememelidir.

## Hackathon teslim kontrolü

Katılımcı rehberindeki teslim paketi beş öğe ister:

- GitHub/GitLab kod deposu ve açılabilir demo
- 2–3 adımda kurulumu anlatan README ve örnek demo verisi
- Resmi şablona göre hazırlanmış 8 sayfalık proje raporu
- Resmi 16:9 şablonda 14 slaytlık jüri sunumu
- Ağ veya sahne sorunu için 1–2 dakikalık yedek ekran kaydı

Jüri; ana senaryonun uçtan uca çalışmasını, hatalı girdilerin anlaşılır biçimde ele alınmasını ve çıktının sabit örnek metin yerine gerçekten API/veri akışından üretilmesini kontrol eder. Bu prototipte bazı sınırlar aşağıdaki bölümde belirtilmiştir; demoda var olmayan özellikleri çalışıyor gibi sunmayın. Partner şirket bonusu otomatik değildir: rehberdeki koşula göre ilgili şirket problemine uyumlu çalışan prototip ve raporda şirket özelindeki değer önerisi gerekir.

## API özeti

- `POST /api/buildings` — bina, kat ve daire kayıtlarını oluşturur.
- `POST /api/join` — daire koduyla sakin kaydı oluşturur veya aynı cihaz kaydını günceller.
- `GET /api/buildings/{id}` — bina, daire kodları ve katılım sayılarını döndürür.
- `POST /api/buildings/{id}/incidents/simulate` — deprem tatbikatı başlatır.
- `POST /api/incidents/{id}/check-ins` — kişinin ve hanesindeki bağımlıların durumunu kaydeder.
- `POST /api/incidents/{id}/observations` — komşunun bir sakin veya hane üyesi için `seen` / `not_seen` gözlemini kaydeder.
- `GET /api/buildings/{id}/status` — daire ve kişi durumlarıyla komşu gözlemlerini döndürür.
- `GET /api/events?device_id=...&after_id=...` — uygulama açıkken deprem olaylarını verir.
- `GET /api/map/heat` — binaların katılım ve yoklama özetini döndürür.
- `POST /api/apartments/{id}/renew-code` — daire kodunu yeniler.
- `POST /api/incidents/{id}/end` — tatbikatı bitirir.

Ayrıntılı örnekler [`docs/api.md`](docs/api.md) içindedir.

## Demo sınırları

Bu servis yerel demo içindir. Kimlik doğrulaması ve yönetici yetkilendirmesi yoktur; internete açık çalıştırmayın. Android uygulaması açıkken aktif deprem olaylarını üç saniyede bir sorgular ve izin verilmişse yerel Android bildirimi gösterir. Uygulama kapalıyken güvenilir teslimat sağlayan FCM/APNs entegrasyonu yoktur.

Gerçek kullanımdan önce kimlik doğrulama ve erişim denetimi, TLS, kısıtlı CORS, kötüye kullanım önleme, veritabanı geçişleri, açık rıza ve saklama kuralları, denetim kayıtları ve push bildirim altyapısı gerekir. Demo sırasında sentetik veri kullanın.

Yanıt gelmemesi kişinin tehlikede olduğunu kanıtlamaz; `no_response` olarak gösterilir. Komşu gözlemi de kesin güvenlik doğrulaması değildir. Prototip profesyonel arama kurtarma kararlarının yerine geçmez.

## Diğer belgeler

- API uçları: [`docs/api.md`](docs/api.md)
- Mimari ve veri ilkeleri: [`docs/architecture.md`](docs/architecture.md)
- Flutter uygulaması ve derleme: [`mobile/README.md`](mobile/README.md)
