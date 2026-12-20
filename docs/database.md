# Veri modeli ve eksikler

## Paylaşılan veri modeli

Aşağıdaki alanlar MVP veri sözleşmesinin başlangıç taslağıdır. Kimlik alanları için UUID, zaman damgaları için UTC ve ISO 8601 kullanılması önerilir.

| Varlık | Alanlar | Not |
| --- | --- | --- |
| `Building` | `id`, `name`, `address`, `latitude`, `longitude`, `floor_count`, `apartment_count` | Koordinat nullable olabilir; adresle birlikte manuel veya harita kaynağından gelebilir. |
| `Apartment` | `id`, `building_id`, `floor_number`, `apartment_number`, `join_code_hash` | Kat/daire numarası bina içinde benzersiz olmalı. Kat numaralandırması (zemin/bodrum) netleşmeli. Katılım kodunun kendisi değil özeti saklanmalı; kodun süresi ve yenilenmesi tanımlanmalı. |
| `Household` | `id`, `apartment_id`, `manager_user_id` | `manager_user_id` için kullanıcı hesabı varlığı henüz listede yok. Bir dairede birden fazla hane hesabı olup olamayacağı belirlenmeli. |
| `Resident` | `id`, `household_id`, `name`, `contact_info` | İsim/iletişim kişisel veridir. İletişim alanı erişimi sınırlandırılmalı; çocuk/bağımlı kişi için hesap sahibinin kim olacağı belirlenmeli. |
| `Room` | `id`, `resident_id`, `room_type`, `facade_direction`, `window_view` | Oda krokisi gerektirmez. Bir kişi için birden fazla oda/kayıt mümkün olabilir. Uyku odası, bulunma ihtimali ve cephe ifadesi tanımlanmalı. |
| `CheckIn` | `id`, `resident_id`, `status`, `timestamp`, `source` | Öneri: `status` için `safe`, `need_help`, `not_in_building`, `no_response`; sonuncusu kişi yanıtı değil sistem durumu olarak modellenebilir. Değişmez kayıt geçmişi tutulmalı. |
| `AssemblyPoint` | `id`, `name`, `address`, `latitude`, `longitude`, `source`, `is_verified` | Kaynağın kim/kurum olduğunu ve doğrulama zamanını da tutmak yararlı olur. |
| `AssemblyArrival` | `id`, `resident_id`, `assembly_point_id`, `reported_at`, `verification_type`, `status` | GPS yakınlığı ile manuel beyan ayrı doğrulama türleri olmalı; GPS, kişinin orada olduğunu kesin kanıtlamaz. |
| `IncidentReport` | `id`, `building_id`, `report_type`, `description`, `latitude`, `longitude`, `source`, `verification_status`, `created_at` | İhbarı yapan kullanıcı/rol, güncelleme zamanı ve doğrulayan ekip/kullanıcı alanları eksik. Silmek yerine durum değişiklik geçmişi önerilir. |

## İlişki özeti

- Bir `Building` çok sayıda `Apartment` içerir.
- Bir `Apartment` bir veya daha çok `Household` içerebilir (ürün kararı gerekir).
- Bir `Household` bir veya daha çok `Resident` içerir.
- Bir `Resident` için bir veya daha çok `Room`, `CheckIn` ve `AssemblyArrival` kaydı olabilir.
- Bir `AssemblyPoint` birden çok varış kaydına bağlanabilir.
- Bir `Building` birden çok `IncidentReport` alabilir.

## Şemada tamamlanması gereken ortak konular

1. **Kullanıcı ve yetki modeli:** `User` tablosu yok; `manager_user_id` ve rol tabanlı yönetici/sakin/kurtarma girişi bunu gerektiriyor. Asgari alanlar: `id`, `auth_subject` veya güvenli kimlik bilgisi referansı, `role`, `created_at`, `is_active`. Parola düz metin tutulmamalı; MVP'de harici demo yetkilendirmesi kullanılıyorsa bu açıkça belgelenmeli.
2. **Veri yaşam döngüsü:** oluşturulma/güncellenme zamanı, pasife alma/silme yaklaşımı ve saklama süresi tanımlanmalı.
3. **Doğrulama izi:** bildirim kaynağı, doğrulama durumu, doğrulayan, doğrulama zamanı ve durum geçmişi ayrıştırılmalı. Komşu bildirimi kendiliğinden doğrulanmış sayılmamalı.
4. **Kısıtlar:** dış anahtarlar, bina içi daire numarası benzersizliği, koordinat aralıkları, enum değerleri ve gerekli alanların nullable olup olmadığı tanımlanmalı.
5. **Gizlilik:** `contact_info` için erişim sınırı, açık rıza/yetki, minimum veri ve saklama/silme kuralları tasarlanmalı. Demo verileri sentetik kalmalı.
6. **Yoklama anlamı:** “yanıt yok” bir sakin cevabı değildir; zaman aşımı/yanıt alınamadı durumu olmalı ve enkazda olma sonucu çıkarmamalı.

## Repo içindeki eksikler

İstenen klasör ağacının ana dizinleri mevcut. Ancak şu an bu dizinlerin çoğu yalnızca boş paket/README iskeletlerinden oluşuyor:

- `mobile/pubspec.yaml` ve Android platform projesi yok; mevcut `mobile/lib/main.dart` yalnızca başlangıç metni gösteriyor. Bu nedenle Flutter uygulaması henüz derlenebilir bir proje değil.
- `backend/app/models/`, `schemas/`, `api/` ve `services/` içinde veri modeli, doğrulama şemaları ve iş uç noktaları henüz tanımlı değil. Şu an yalnızca `/health` var.
- `algorithm/engine/` ve `algorithm/models/` henüz karar/öncelik kuralları içermiyor.
- Mobil özellik klasörlerinde ekran/akış kodları henüz yok.
- Gerçek veri tabanı bağlantısı ve şema/migrasyon dosyaları yok.

Bu nedenle paylaşılan Building/Apartment/Household/Resident/Room/CheckIn/AssemblyPoint/AssemblyArrival/IncidentReport modeli şu anda dokümante edildi; uygulama koduna henüz uygulanmış değil.
