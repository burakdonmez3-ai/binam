# Demo API

FastAPI ve SQLite, aynı yerel sunucuya bağlanan telefon ve emülatörler arasında kalıcı demo verisi sağlar. Depo kökünden `run_backend_demo.bat` ile veya aşağıdaki komutla başlatın:

```powershell
python -m uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000
```

`/health` sağlık kontrolü, `/docs` etkileşimli API belgeleridir.

## Akış ve uçlar

1. `POST /api/buildings`, yönetici cihaz kimliği, adres, koordinat ve `{floor, number}` daire listesiyle binayı kaydeder; her daire için sekiz karakterli kod üretir.
2. `POST /api/join`, `{code, display_name, device_id}` ile sakin kaydeder. Aynı cihaz ve kod tekrar kullanılırsa kayıt güncellenir; farklı cihaz ayrı sakin olarak eklenir.
3. `GET /api/buildings/{id}`, bina ve daireleri, kodları ve katılan kişi sayılarını döndürür.
4. `POST /api/buildings/{id}/incidents/simulate`, deprem tatbikatı başlatır ve olay kaydı oluşturur.
5. `GET /api/events?device_id=...&after_id=...`, katılan uygulamalara aktif tatbikat olaylarını verir; bitmiş eski tatbikatları yeniden oynatmaz. Flutter uygulaması açıkken yaklaşık üç saniyede bir sorgular.
6. `POST /api/incidents/{incident_id}/check-ins`, `safe`, `need_help` veya `not_in_building` durumunu kaydeder. Hane üyeleri `dependent_statuses` listesinde kişi başına ayrı `{display_name, status}` değerleriyle gönderilir. Eski istemci uyumu için `dependent_names` verilirse ana kişinin durumu bu isimlere de uygulanır.
7. `POST /api/incidents/{incident_id}/observations`, komşu gözlemini kaydeder. Gövde alanları: `observer_id`, `target_id`, `target_kind` (`resident` veya `dependent`) ve `status` (`seen` veya `not_seen`). Gözlemci ve hedef aynı binada olmalı, olay aktif olmalıdır. Aynı gözlemci aynı kişiyi yeniden işaretlerse kayıt güncellenir.
8. `GET /api/buildings/{id}/status`, daire ve kişi durumlarını, son komşu gözlemini (`neighbor_observation`, `observed_at`) ve kişi sayılarını döndürür. Daire durumu `probable` olabilir. `no_response`, yalnızca yanıt gelmediğini belirtir.
9. `GET /api/map/heat`, bina, kayıtlı kişi, yanıt ve teyit bekleyen kişi sayılarını döndürür. Harita bu uçtan yaklaşık beş saniyede bir veri alır.
10. `POST /api/apartments/{id}/renew-code`, daire kodunu yeniler. `POST /api/incidents/{id}/end`, aktif tatbikatı kapatır.

## Demo sınırları

SQLite verisi API sunucusunun çalıştığı bilgisayarda tutulur. Android emülatörü `10.0.2.2:8000` kullanır; aynı Wi-Fi’daki telefon için `--dart-define=API_BASE_URL=http://<bilgisayar-ip-adresi>:8000` verin. Windows güvenlik duvarında özel ağdan erişime izin verin.

Bu demo API kimlik doğrulaması veya yönetici yetkilendirmesi yapmaz. İnternete açık çalıştırmayın. Android istemcisi olay gördüğünde yerel bildirim gösterebilir; uygulama tamamen kapalıyken güvenilir teslimat için FCM/APNs ve cihaz belirteçleri gerekir. Gerçek kullanımdan önce kimlik doğrulaması, TLS, kısıtlı CORS, kötüye kullanım önleme, veritabanı geçişleri, açık rıza/saklama kuralları ve denetim kayıtları eklenmelidir.
