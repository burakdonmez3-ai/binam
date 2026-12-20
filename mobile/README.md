# Yan Yana Android uygulaması

Flutter uygulaması, yerel FastAPI demo sunucusuyla bina, daire katılımı, deprem yoklaması ve komşu gözlemlerini paylaşır.

## Çalıştırma

Önce depo kökünde `run_backend_demo.bat` dosyasını açıp sunucuyu çalışır bırakın.

Emülatörde:

```powershell
flutter pub get
flutter run
```

Emülatör varsayılan olarak `http://10.0.2.2:8000` adresini kullanır.

Gerçek telefona release APK üretmek için bilgisayarın aynı Wi-Fi’daki IPv4 adresini `ipconfig` ile bulun:

```powershell
flutter build apk --release --dart-define=API_BASE_URL=http://192.168.1.10:8000
```

Örnekteki IP’yi kendi bilgisayar adresinizle değiştirin. APK `build/app/outputs/flutter-apk/app-release.apk` konumundadır. Android Studio’dan açmak için `mobile/` klasörünü proje olarak seçin. Backend kodu güncellendiyse önce çalışan sunucuyu yeniden başlatın.

## Durum ve yönetici akışları

- Kayıtlı yönetici binaları cihazda saklanır ve yönetici giriş ekranında tekrar açılabilir. Yeni bina eklemek ayrı bir eylemdir.
- Daire katılım sayısı, kat ve daire numarası birlikte eşleştirilerek gösterilir.
- `Gördüm · muhtemelen güvende` ve `Görmedim · teyit bekliyor` gözlemleri aktif deprem olayıyla birlikte backend’e yazılır; ekrandaki otomatik yenileme bunları silmez.
- Bir kişinin kendi doğrudan güvenlik bildirimi, komşu gözlemiyle değiştirilmez.
- Deprem tatbikatı olayı aktif uygulamalara tek kez açılır; eski bitmiş tatbikatlar tekrar gösterilmez. Android bildirim izni verilmişse yerel bildirim gösterilir.
- Durum gönderme düğmesi istek sürerken kilitlenir. Hane üyelerinin seçilmiş durumları tek istekte, kişi başına ayrı değer olarak gönderilir.
- FCM/APNs olmadığı için uygulama tamamen kapalıyken güvenilir push bildirimi gönderilmez.
