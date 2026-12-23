# AGENTS
FinansAgent: kişisel ekstreleri salt okuma ile analiz eden Python uygulaması.
- Demo: `python demo.py` (Python 3.10+; tarayıcı otomatik açılır).
- Desktop: Windows'ta `EXE_OLUSTUR.bat`; Outlook Classic gerekli.
- Test: `python evaluate.py`. Gerçek model değerlendirme: `python evaluate.py --live` (kullanıcının API anahtarını gerektirir).
- Yalnızca sentetik veri kullan. Gerçek ekstre, DB, log, .env, erişim bilgisi ve kişisel alanları asla commit etme.
- Model yalnızca izinli araçları seçebilir; asla shell, ağ, posta, yazma veya ödeme yetkisi verilemez.
- Salt okuma, PDF mutabakatı, mükerrer dönem koruması ve mevcut kullanıcı veritabanı yolu korunur.
- Sayıları Decimal ile kodda hesapla; modelden sayı uydurmasını isteme. Geçmişe dayalı uyarı kesin hata değildir.
- Değişiklikte test ve dokümanları güncelle; başarısız ve atlanan testleri saklama.
- Kaynak kodun tamamını ve git staged listesini hassas veri açısından kontrol etmeden yayınlama. Güncel resmi dokümanları kullan.
