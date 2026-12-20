# Mimari

Flutter istemci `mobile/`, HTTP API `backend/`, bağımsız karar ve öncelik kuralları `algorithm/` altında tutulur.

## Veri ilkeleri

- Kişi yanıt vermediyse durum "yanıt yok/teyit gerekli" olarak kalır; enkaz altında olduğu sonucu çıkarılmaz.
- Konum bilgisi kat, daire ve beyan edilen oda yönü/cephe ile yaklaşık olarak ifade edilir; kesin koordinat iddiası yoktur.
- Sakin, komşu ve ekip bildirimlerinin kaynağı ile doğrulama durumu ayrı alanlardır.
- Prototip ve örneklerde yalnızca sentetik veri kullanılır.
