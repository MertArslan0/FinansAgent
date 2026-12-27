# PROGRESS

## V1–V4 (geçmiş çalışmadan yeniden oluşturulmuş günlük)

* Yemek siparişi otomasyonu denendi; CAPTCHA nedeniyle finans analizine geçildi.
* PDF'deki eski gömülü karakter kodlaması ayrıştırıldı, ekstre toplamıyla mutabakat eklendi; uyuşmayan belge reddediliyor.
* V1: Tkinter, SQLite, ay seçimi, grafik ve sohbet. Windows EXE kullanıcı tarafından çalıştırıldı.
* V2: Microsoft Graph / OAuth denendi, kişisel hesapta Entra dizini olmadığı için Client ID alınamadı.
* V3: Outlook Classic COM + PowerShell, salt okuma amaçlı. Kullanıcı Eylül ekstresinin otomatik bulunduğunu doğruladı.
* V4: Öncelikli anomali sekmesi, medyan karşılaştırması ve tekil veri koruması; kullanıcı EXE'yi oluşturdu.

## V5 planı (23 Aralık)

1. Özel ve kamuya açık veriyi ayır: sadece sentetik demo, gerçek SQLite yerelde.
2. Context: system instruction, dönem bağlamı ve SQLite hafızası.
3. Action: sınırlı şemalı LLM function calling; yerel araçlar hesaplama yapar. API yoksa deterministik yönlendirme.
4. Control: allowlist, sınırlandırılmış giriş/çıkış, yapılandırılmış trace; puanlı değerlendirme derinlemesine.
5. Bağımsız tarayıcı demosu tek komut ve gerçek UI gezinmesiyle video; mevcut Windows Outlook sürümü korunur.
6. README ve AGENTS, test raporu ve kamuya açık GitHub deposu için temiz paket.

## V5 uygulama

* LLM sınırlı araç seçimi ve kullanıcı onayı; API kullanılmazsa yerel deterministik yol. Şema dışı çağrı reddedilir. Buluta satır/veri gönderilmez.
* Uydurma veriyle standart kütüphaneye dayalı localhost demo; ayrı grafik, anomali, trace, test paneli.
* Test fixture ilk çalışmada kolon sıralaması nedeniyle hata verdi; düzeltilerek 32/32 puan alındı. HTTP state/ask/eval ve HTML smoke testi geçti. Canlı model anahtarı bulunmadığından test edilmedi.
* Playwright otomatik kayıt scripti hazırlandı; ortamda Chromium başlatıcı var ancak çalıştırılabilir dosya yok. Gerçek ekran video render'ı Windows üzerinde bekliyor. Orijinal müzik üretildi ancak yerel aktarım aracı yok, mux edilemedi.
* GitHub CLI oturumu yok; temiz paket hazırlanır, kullanıcı hesabında herkese açık depo oluşturma/yayınlama bekliyor.
* INTENT önceki kullanıcı taleplerinden yazıldı, kullanıcı onayı bekliyor.



\## 23.12.2026 - Final Validation



\- Windows EXE successfully built and launched.

\- User confirmed application works.

\- Offline and mock evaluation: 32/32 (100%).

\- Live Gemini evaluation: 8/20 (40%).

\- Correct routing among Gemini responses: 8/9 (88.9%).

\- API rate limit and timeout limitations documented.

\- Windows SQLite permission issue resolved.

\- Gemini timeout increased to 45 seconds.

\- Automated Playwright demo recording completed.

\- AI-generated background music added.

\- Final MP4 demonstration prepared.

\- GitHub repository and README updated.



Remaining:

\- Repeat live Gemini evaluation after quota renewal.

\- Final assignment requirements review.



## 27.12.2026 - Final validation

- Repeated live Gemini evaluation: 11/20 (55%).
- Correct routing among Gemini responses: 11/12 (91.67%).
- Fallback activated in all 8 service failures.
- Updated README with final results and technology choices.
- Project ready for submission.
