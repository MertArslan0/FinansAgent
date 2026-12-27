# FinansAgent V5
AI-Powered Engineer bitirme projesi — Türkçe kişisel kredi kartı ekstre asistanı.

## Tek komutla dene
Python 3.10+ yüklü bir bilgisayarda depo klasöründe:
```sh
python demo.py
```
Tarayıcıda http://127.0.0.1:8765 açılır. Demo tamamıyla sentetik veridir; hesap, Outlook, API anahtarı veya üçüncü taraf Python kütüphanesi gerektirmez. Yerel HTTP servisini Ctrl+C ile durdurun. Demo gerçek posta kutusuna/veritabanına bağlanmaz.

## Windows / gerçek Outlook
Windows'ta Outlook **Classic** açık ve senkronize olmalı; yeni Outlook COM desteklemez.
`EXE_OLUSTUR.bat` PyMuPDF ve PyInstaller yükler, `dist/FinansAgent/FinansAgent.exe` oluşturur.
Outlook bağla / güncelle ile e-posta adresini tanımlayın. Son 180 gün Gelen ve Gönderilen klasörleri/alt klasörlerde Wings konulu veya Wings adlı PDF eklerini okur. PDF hesabın kesim tarihi ve toplamı doğrulanır. Aynı dönem tekrar eklenmez. Program kapalıyken tarama yapılmaz.
Önceki V3/V4 veritabanı ve ayarlar korunur (%LOCALAPPDATA%/FinansAgent). Gerçek verileri GitHub'a taşımayın. Çalışan V3/V4 Outlook entegrasyonu kullanıcı tarafından doğrulandı; V5 Windows EXE başarıyla oluşturuldu ve uygulamanın çalıştığı kullanıcı tarafından doğrulandı.

## İsteğe bağlı gerçek LLM
Google AI Studio'da kendi API anahtarınızı oluşturun. `.env.example` dosyasını `.env` olarak kopyalayın, GEMINI_API_KEY değerini yalnızca yerel dosyaya yazın. Model kodu GEMINI_MODEL ile değiştirilebilir (varsayılan gemini-helium; hesabınıza açık bir function-calling destekli model kullanın). Ücret/kota sağlayıcınıza bağlıdır.
Masaüstü EXE kullanıyorsanız .env dosyasını EXE yanına koyun; tarayıcı demosunda proje klasörüne. UI'daki Gemini onay kutusunu açın. API anahtarı olmadan uygulama yerel modda çalışır.
Modelin işi **tek bir salt okunur araç seçmek**. Yalnızca kullanıcı sorusu, seçili ay ve mevcut dönem adları gönderilir; ekstre satırları, e-posta, banka bilgileri, araç çıktıları gönderilmez. Kullanıcı sorusuna hassas veri yazmamalıdır. Fonksiyon çağrısı şeması doğrulanır, izinli olmayan araçlar engellenir. Model hatasında yerel karar motoruna düşer; trace modu açıkça gösterilir. Modelden finansal hesap üretmesi istenmez.
Canlı Gemini API testi Windows ortamında gerçekleştirildi. Sonuçlar Final Evaluation bölümünde belirtilmiştir.

## Mimari
```
Outlook Classic -> PowerShell COM -> Wings PDF -> PyMuPDF + mutabakat -> SQLite
                                      |
Soru + dönem bağlamı -> LLM (isteğe bağlı) / yerel router
                                      |
                         allowlist + argüman doğrulama
                                      |
                    yerel salt-okunur finans araçları
                                      |
                      Tkinter / tarayıcı demo + trace
```

## Kurs konuları ve nerede kullanıldı
| Alan | Konu | Kod / kullanım |
|---|---|---|
| Context | System Prompt | llm_agent.py SYSTEM: rol, dönem formatı, salt okuma sınırları |
| Context | Context Engineering | Yalnız soru + dönem listesi; PDF veya ham işlemler modele verilmez |
| Context | Memory | agent.py Data: SQLite geçmişi ve seçili dönem |
| Action | Tools / Function Calling | llm_agent.py: 7 araç, Gemini functionDeclarations, local dispatcher |
| Action | Agent | run(): sorguyu yönlendirir, doğrular, seçilen aracı çalıştırır, fallback |
| Action | Harici servis | outlook_sync.py + outlook_classic.ps1: Outlook Classic PDF erişimi |
| Control | Harness / Guardrails | şema + izin listesi, mutabakat, veri sınırı; yalnız salt okuma |
| Control | Observability | mode, tool, period, duration_ms, status; web trace paneli, yerelde tool_trace.jsonl |
| Control | Evaluation | evaluate.py, değerlendirme sonucu evaluation.json; derinlemesine konu |

## Ölçüm — Evaluation Harness
```sh
python evaluate.py
```
Ölçülen sonuç: **32/32 (%100)**, 20 soru yönlendirme + 12 hesaplama, veri koruma, anomali, araç güvenliği ve trace testi. Canlı LLM başarısı değildir: üç test model çağrısının simülasyonuyla tool-call sınırlarını doğrular. Örnek Kasım verisi net 2.560 TL, iade dahil. HTTP API smoke testi de geçti.
Gerçek LLM ile ayrı ölçüm:
```sh
python evaluate.py --live
```
20 sorunun doğru tool/period seçimini ve gemini modunu ölçer; fallback başarı sayılmaz. API olmayan ortamda sonuç uydurulmaz; evaluation_live.json yerel kalır.

## AI tarafından oluşturulan gerçek arayüz demosu
`DEMO_VIDEO_OLUSTUR.bat` veya Python + Playwright kuruluysa `python record_demo.py`, örnek veriyle gerçek tarayıcı ekranında otomatik gezinir, Türkçe altyazılar ve geçişler ekler. video demo_video/ altında WebM olarak kaydedilir; FFmpeg PATH'teyse MP4 de oluşur. İsteğe bağlı orijinal müzik dosyasıyla `python record_demo.py --music parca.wav`. Windows ortamında demo kaydı başarıyla tamamlandı. Yapay zekâ tarafından üretilen fon müziği eklenerek 52 saniyelik MP4 video hazırlandı.

## Güvenlik ve kapsam
Kamuya açık paket yalnızca sentetik veri içerir. .gitignore kişisel DB, PDF, CSV, API anahtarları, log ve Outlook ayarlarını dışlar. Outlook mail silmez/göndermez; banka linki açmaz; ödeme yapmaz. Anomali kuralları kesin hata/dolandırıcılık kararı vermez. En az 3 geçmiş iş yeri işlemi, en az 2 kat medyan ve 500 TL fark yüksek harcama işaretlemesi için başlangıç kriterleridir. Belirsiz iş yerleri ve dijital/HGS harcamaları düşük öncelikli inceleme önerisidir.

## Güncel resmi referanslar
- [Gemini function calling](https://ai.google.dev/gemini-api/docs/function-calling)
- [Gemini REST generateContent](https://ai.google.dev/api/generate-content)
- [Gemini modelleri](https://ai.google.dev/gemini-api/docs/models)
- [PyInstaller](https://pyinstaller.org/en/stable/usage.html)
- [PyMuPDF](https://pymupdf.readthedocs.io/en/latest/)
- [Playwright video kaydı](https://playwright.dev/python/docs/videos)

## Final Evaluation - 23.12.2026

| Test | Result |
|---|---|
| Offline + Mock Evaluation | 32/32 (100%) |
| Live Gemini Evaluation | 8/20 (40%) |
| Correct Routing Among Gemini Responses | 8/9 (88.9%) |

Live evaluation was affected by API rate limits
(HTTP 429) and timeout errors.

The agent supports local fallback when the
Gemini API is unavailable.

Improvements:
- Fixed SQLite connection cleanup on Windows.
- Increased Gemini timeout from 20 to 45 seconds.
- Improved HTTP error reporting.
- Completed automated demo video.

[Demo videosunu izle](docs/FinansAgent_Demo_Final.mp4)


## Final Live Evaluation - 27.12.2026

- Offline + Mock: 32/32 (100%).
- Live Gemini: 11/20 (55%).
- Correct routing among Gemini responses: 11/12 (91.67%).
- Fallback activated in 8/8 service failures.

Free-tier API limits, HTTP 429 in earlier tests, HTTP 503 and timeouts affected live evaluation. Local fallback ensures continued operation without cloud access.

## Teknoloji Secimlerinin Gerekceleri

- Python: simplicity and cross-platform development.
- Gemini: free-tier access and native function calling.
- SQLite: lightweight local persistence and privacy.
- PyMuPDF: PDF transaction extraction.
- Outlook COM: local email integration.
- Playwright: automated demonstration recording.
- PyInstaller: Windows executable distribution.
