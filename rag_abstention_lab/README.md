# Yanıt Vermekten Kaçınma Laboratuvarı

Belgeye dayalı soru-cevap sistemlerinde (RAG) **hangi durumda yanıt verilmesi, hangi durumda reddedilmesi gerektiğine** karar veren yöntemleri aynı koşullarda karşılaştıran yerel bir uygulama.

Aynı soru, aynı bulunan kanıtlar ve aynı dil modeliyle beş yöntem çalışır:

| Yöntem | Karar kuralı | Kod |
|---|---|---|
| Standart sistem | Her zaman yanıt verir (karşılaştırma için alt sınır). | `core.py` |
| Benzerlik eşiği | En yakın parçanın benzerliği eşiğin (varsayılan 0,80) altındaysa reddeder. | `core.py` |
| Hakem model | Ayrı bir model çağrısı kanıtı tam / kısmi / yetersiz diye sınıflandırır; güven puanı eşiğin (0,70) altındaysa reddeder. | `core.py`, `app.py` |
| Kaynak kapısı | Model bir cümle numarası seçip yanıtı o cümleden birebir kopyalar; kod alıntının cümlede geçtiğini denetler. | `extractive_answering.py` |
| **Soruyu görmeyen doğrulayıcı (önerilen)** | Kaynak kapısından geçen alıntıyı denetler: ayrı bir model çağrısı yalnızca belge başlığını, kaynak cümleyi ve yanıtı görüp bu cümlenin yanıtladığı dört soruyu yazar; sorudaki bir kelimenin ne cümlede ne bu sorularda karşılığı varsa kod yanıtı reddeder ve o kelimeyi gösterir. | `blind_verifier.py` |

Doğrulayıcının ölçümlerde kullanılan sürümü `storage/exp_blind.py` dosyasındadır; kaydedilmiş 186 araştırma sorusunda iki sürüm aynı kararı verir. Arayüz her kararın gerekçesini sayılarıyla gösterir ve bulunan kanıtların tam metnini açar. Arayüzde iki soru seti vardır: 27 soruluk gösterim seti ve ölçümde kullanılan 50 soruluk birinci ayrılmış test seti (`storage/fresh_cases.py`, değiştirilmeden). Gerçek deney sonuçları `storage/app_cache.json` dosyasında saklanır; sunucu yeniden başlasa da model yeniden çağrılmaz.

## Kurulum ve çalıştırma

Python 3.10–3.12 ve [Ollama](https://ollama.com/download) gerekir.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
ollama pull qwen3.5:4b
uvicorn app:app --host 127.0.0.1 --port 8000
```

Tarayıcıda **http://127.0.0.1:8000** adresini açın.

- Sayfada yalnızca üç açılır menü vardır: soru seti, benzerlik eşiği ve hakem güven eşiği. Serbest metin alanı ve kaydırıcı yoktur; aynı seçim her zaman aynı sonucu verir.
- Gerçek sonuçlar `storage/app_cache.json` dosyasındadır; sayfa model çağırmadan açılır. Dosya yoksa sorular `intfloat/multilingual-e5-small`, Chroma ve Ollama ile bir kez çalıştırılıp kaydedilir.
- Belge (`POST /api/upload`, TXT, MD, metin içeren PDF) ve soru (`POST /api/cases`) ekleme yalnızca programlama arayüzü üzerinden yapılır. API'deki `mode: "demo"` sentetik örnek verilerle çalışır; arayüzde kullanılmaz.
- Ortam değişkenleri: `OLLAMA_URL` (varsayılan `http://localhost:11434`), `EMBEDDING_MODEL`.

Birim testleri (dil modeli gerektirmez):

```powershell
python -m pytest -q tests
```

## Dosyalar

| Dosya | İçerik |
|---|---|
| `app.py` | FastAPI uç noktaları, `VectorEngine` (E5 + Chroma), dil modeli çağrıları, bir sorunun beş yöntemle işlenmesi (`real_row`) |
| `core.py` | Belge parçalama, eşik kararları, ölçütler, risk-kapsama eğrisi (ağ ve disk işlemi yok) |
| `extractive_answering.py` | Kaynak kapısı: cümle seçimi ve birebir alıntı denetimi |
| `blind_verifier.py` | Soruyu görmeyen doğrulayıcı (önerilen yöntem) |
| `sample_data.py` | Hazır belgeler, 24 etiketli soru, 3 yakın ıskalama sorusu (feribot belgesi) ve gösterim verileri |
| `static/index.html` | Tek dosyalık arayüz: yöntemlerin anlatımı, karar tabloları, gerekçeli soru paneli |
| `tests/test_core.py` | 9 birim testi |

### Ölçüm betikleri (`storage/`)

Raporda ve sunumda verilen bütün sayılar bu betiklerle üretilmiştir. Her model çağrısının sonucu `placebo_runs_*.json` dosyalarında saklandığı için betikler yeniden çalıştırıldığında model çağırmadan aynı sonuçları verir.

| Dosya | Görev |
|---|---|
| `exp_placebo.py` | Ortak altyapı: arama, kaynak kapısı, hakem model, modelin kendi kararı, önbellek |
| `exp_blind.py` | Soruyu görmeyen doğrulayıcı (dondurulmuş yöntem) |
| `exp_blind2.py`, `exp_blind3.py` | Denenip elenen 2. ve 3. sürümler (olumsuz sonuç olarak saklanır; diğer betikler bunları içe aktarır) |
| `exp_tiers.py`, `exp_fresh4.py` | Önbellekten vaka bazında karar okuma, 4. ayrılmış setin yükleyicisi |
| `exp_heldout.py` | Dondurulmuş yöntemin ayrılmış setlerde çalıştırılması |
| `exp_xquad.py` | Herkese açık XQuAD-TR verisiyle 60 eşleştirilmiş soru çifti |
| `exp_nli.py` | Doğal dil çıkarımı modeliyle karşılaştırma |
| `exp_stats.py` | Eşit kapsamada karşılaştırma, McNemar testi, bootstrap aralıkları |
| `exp_report.py`, `exp_rc_plot.py` | Özet tablolar ve risk-kapsama grafiği |
| `hard_cases.py`, `fresh_cases*.py`, `extended_data.py`, `rubric*.py` | Soru setleri ve değerlendirme ölçütleri |
| `external_data/xquad.tr.json` | XQuAD Türkçe verisi (CC BY-SA 4.0) |

Örnek: kayıtlı sonuçlardan istatistik tablosunu yeniden üretmek için

```powershell
cd storage
python exp_stats.py --from-rows
```

## Bilinen sınırlılıklar

- Doğrulayıcı farklı kelimelerle sorulan cevaplanabilir soruları sık reddeder; eş anlamlıları tanımaz.
- Karşılaştırma, kullanıcının sorusuyla değil modelin sorudan çıkardığı talep cümlesiyle yapılır; model soruyu değiştirirse hata kaçabilir.
- Soru setleri kısa, kurgusal belgelere dayanır ve tek kişi tarafından etiketlenmiştir.
- Uygulama tek kullanıcılı, yerel bir prototiptir; kimlik doğrulama içermez ve internete açılmamalıdır.
