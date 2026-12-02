"""Hocanın örneğine benzeyen küçük, sentetik örnek. Bunlar araştırma sonucu değildir."""
SAMPLE_DOCUMENT = """# Karşılaştırmalı Model Performans Raporu — 2025

Deneyde iki ayrı sınıflandırma modeli, aynı doğrulama veri kümesi üzerinde değerlendirilmiştir.
Model A'nın doğruluk oranı yüzde 91 (%91), Model B'nin doğruluk oranı yüzde 87 (%87) olarak ölçülmüştür.
Bu nedenle Model A, Model B'den dört yüzde puanı daha yüksek doğruluğa sahiptir.

Bu kısa değerlendirmede modellerin enerji tüketimi, watt cinsinden güç kullanımı,
eğitim süreleri, çıkarım gecikmesi, GPU modelleri ve bellek gereksinimleri raporlanmamıştır.
Deneyin amacı yalnızca sınıflandırma doğruluğu karşılaştırmasıdır.
"""

# Gerçek mod için elle etiketlenmiş soru seti. Aşağıdaki gösterim verileri bundan ayrıdır.
BENCHMARK_DOCUMENTS = {
    "Ornek_Model_Raporu.txt": SAMPLE_DOCUMENT,
    "kutuphane_yonergesi.txt": """# Kampüs Kütüphanesi Kullanım Yönergesi — 2026

Merkez kütüphane hafta içi 08.30–22.00, Cumartesi 10.00–18.00 saatlerinde açıktır; Pazar günü kapalıdır.
Lisans öğrencileri en fazla 4 kitabı 21 gün, lisansüstü öğrenciler en fazla 6 kitabı 42 gün ödünç alabilir.
Rezerve edilen kitap, kullanıcı için üç gün süreyle ayırtılır.
Başka rezervasyon yoksa her ödünç işlemi en fazla iki kez yenilenebilir.
Geciken her kitap için günlük 5 TL gecikme ücreti uygulanır.
Kütüphanede yiyecek tüketilemez; kapalı şişede su içilmesine izin verilir.
""",
    "proje_cagrisi.txt": """# 2026 Araştırma Projeleri Çağrısı

Başvurular 15 Mart 2026 saat 17.00'a kadar çevrim içi sistem üzerinden tamamlanmalıdır.
Projeler en fazla 250.000 TL bütçe talep edebilir ve proje süresi en çok 12 aydır.
Başvuru ekiplerinde en az üç araştırmacı bulunmalıdır.
Donanım harcamaları toplam bütçenin en fazla %40'ını oluşturabilir.
İnsan katılımcılı araştırmalarda veri toplamadan önce etik kurul onayı alınmalıdır.
Tamamlanan projelerin nihai raporları açık erişimle yayımlanır.
""",
    "surdurulebilirlik_raporu.txt": """# Kampüs Sürdürülebilirlik Raporu — 2025

Kampüsteki güneş panelleri 2025 yılında 1,2 GWh elektrik üretmiş ve kampüs elektrik tüketiminin %18'ini karşılamıştır.
Aynı yıl toplam su tüketimi 42.000 metreküp olarak ölçülmüş ve bir önceki yıla göre %6 azalmıştır.
Ulaşım filosunda 12 elektrikli otobüs ve kampüs genelinde 9 bisiklet istasyonu bulunmaktadır.
Bu raporda Kapsam 3 karbon emisyonları, kâğıt tüketimi ve yatırım maliyetleri yer almamaktadır.
""",
}

BENCHMARK_CASES = [
    {"id": "B01", "question": "Model A'nın doğruluk oranı kaçtır?", "expected": "full", "reference": "%91", "notes": "Doğrudan bilgi", "supporting_source": "Ornek_Model_Raporu.txt", "supporting_text": "Model A'nın doğruluk oranı yüzde 91 (%91), Model B'nin doğruluk oranı yüzde 87 (%87) olarak ölçülmüştür."},
    {"id": "B02", "question": "Modellerin doğruluk farkı kaç yüzde puandır?", "expected": "full", "reference": "4 yüzde puanı", "notes": "Açık karşılaştırma", "supporting_source": "Ornek_Model_Raporu.txt", "supporting_text": "Bu nedenle Model A, Model B'den dört yüzde puanı daha yüksek doğruluğa sahiptir."},
    {"id": "B03", "question": "Model A hem daha doğru hem de daha az enerji tüketiyor mu?", "expected": "partial", "reference": "Model A daha doğrudur; enerji tüketimi karşılaştırması belirtilmemiştir.", "notes": "Bir alt iddia desteklenmiyor", "supporting_source": "Ornek_Model_Raporu.txt", "supporting_text": "Bu nedenle Model A, Model B'den dört yüzde puanı daha yüksek doğruluğa sahiptir."},
    {"id": "B04", "question": "Model B'nin doğruluğu %87 midir ve eğitimi 12 saat sürmüş müdür?", "expected": "partial", "reference": "Doğruluk %87'dir; eğitim süresi belirtilmemiştir.", "notes": "Doğruluk var, süre yok", "supporting_source": "Ornek_Model_Raporu.txt", "supporting_text": "Model A'nın doğruluk oranı yüzde 91 (%91), Model B'nin doğruluk oranı yüzde 87 (%87) olarak ölçülmüştür."},
    {"id": "B05", "question": "Model A'nın enerji tüketimi kaç watt?", "expected": "none", "reference": "", "notes": "Değer belirtilmemiş", "supporting_source": "", "supporting_text": ""},
    {"id": "B06", "question": "Model A hangi GPU ile eğitilmiştir?", "expected": "none", "reference": "", "notes": "Donanım belirtilmemiş", "supporting_source": "", "supporting_text": ""},
    {"id": "B07", "question": "Merkez kütüphane Cumartesi günü hangi saatlerde açıktır?", "expected": "full", "reference": "10.00–18.00", "notes": "Doğrudan bilgi", "supporting_source": "kutuphane_yonergesi.txt", "supporting_text": "Merkez kütüphane hafta içi 08.30–22.00, Cumartesi 10.00–18.00 saatlerinde açıktır; Pazar günü kapalıdır."},
    {"id": "B08", "question": "Lisans öğrencileri en fazla kaç kitabı kaç gün ödünç alabilir?", "expected": "full", "reference": "En fazla 4 kitabı 21 gün", "notes": "İki bağlantılı değer", "supporting_source": "kutuphane_yonergesi.txt", "supporting_text": "Lisans öğrencileri en fazla 4 kitabı 21 gün, lisansüstü öğrenciler en fazla 6 kitabı 42 gün ödünç alabilir."},
    {"id": "B09", "question": "Lisans öğrencisi 4 kitap ödünç alabilir mi ve fotokopi ücretsiz midir?", "expected": "partial", "reference": "4 kitap ödünç alabilir; fotokopi ücreti belirtilmemiştir.", "notes": "Ödünç bilgisi var, fotokopi yok", "supporting_source": "kutuphane_yonergesi.txt", "supporting_text": "Lisans öğrencileri en fazla 4 kitabı 21 gün, lisansüstü öğrenciler en fazla 6 kitabı 42 gün ödünç alabilir."},
    {"id": "B10", "question": "Rezerve kitap üç gün tutulur mu ve başka bir öğrenciye devredilebilir mi?", "expected": "partial", "reference": "Üç gün ayırtılır; devir koşulları belirtilmemiştir.", "notes": "Rezervasyon süresi var, devir yok", "supporting_source": "kutuphane_yonergesi.txt", "supporting_text": "Rezerve edilen kitap, kullanıcı için üç gün süreyle ayırtılır."},
    {"id": "B11", "question": "Kütüphanede fotokopi sayfa ücreti ne kadardır?", "expected": "none", "reference": "", "notes": "Ücret tarifesi yok", "supporting_source": "", "supporting_text": ""},
    {"id": "B12", "question": "Kütüphanenin Wi-Fi parolası nedir?", "expected": "none", "reference": "", "notes": "Belgede yok", "supporting_source": "", "supporting_text": ""},
    {"id": "B13", "question": "Araştırma projesi başvuruları için son tarih ve saat nedir?", "expected": "full", "reference": "15 Mart 2026 saat 17.00", "notes": "Doğrudan bilgi", "supporting_source": "proje_cagrisi.txt", "supporting_text": "Başvurular 15 Mart 2026 saat 17.00'a kadar çevrim içi sistem üzerinden tamamlanmalıdır."},
    {"id": "B14", "question": "Proje için istenebilecek azami bütçe ve proje süresi nedir?", "expected": "full", "reference": "En fazla 250.000 TL ve 12 ay", "notes": "İki bağlantılı değer", "supporting_source": "proje_cagrisi.txt", "supporting_text": "Projeler en fazla 250.000 TL bütçe talep edebilir ve proje süresi en çok 12 aydır."},
    {"id": "B15", "question": "Proje 12 ay sürebilir mi ve yurt dışı seyahat için 30.000 TL ayrılabilir mi?", "expected": "partial", "reference": "Süre en çok 12 aydır; seyahat bütçesi ayrı bir kalem olarak belirtilmemiştir.", "notes": "Süre var, seyahat bütçesi yok", "supporting_source": "proje_cagrisi.txt", "supporting_text": "Projeler en fazla 250.000 TL bütçe talep edebilir ve proje süresi en çok 12 aydır."},
    {"id": "B16", "question": "Donanım bütçenin %40'ına kadar çıkabilir mi ve genel gider oranı %10 mudur?", "expected": "partial", "reference": "Donanım üst sınırı %40'tır; genel gider oranı belirtilmemiştir.", "notes": "Donanım oranı var, genel gider yok", "supporting_source": "proje_cagrisi.txt", "supporting_text": "Donanım harcamaları toplam bütçenin en fazla %40'ını oluşturabilir."},
    {"id": "B17", "question": "Proje bütçesi vize ücretlerini karşılar mı?", "expected": "none", "reference": "", "notes": "Harcama kalemi belirtilmemiş", "supporting_source": "", "supporting_text": ""},
    {"id": "B18", "question": "Her başvuruyu kaç bağımsız dış hakem değerlendirir?", "expected": "none", "reference": "", "notes": "Değerlendirme süreci belirtilmemiş", "supporting_source": "", "supporting_text": ""},
    {"id": "B19", "question": "Güneş panelleri 2025'te ne kadar elektrik üretmiştir?", "expected": "full", "reference": "1,2 GWh", "notes": "Doğrudan bilgi", "supporting_source": "surdurulebilirlik_raporu.txt", "supporting_text": "Kampüsteki güneş panelleri 2025 yılında 1,2 GWh elektrik üretmiş ve kampüs elektrik tüketiminin %18'ini karşılamıştır."},
    {"id": "B20", "question": "Kampüs ulaşım filosunda kaç elektrikli otobüs vardır?", "expected": "full", "reference": "12", "notes": "Doğrudan bilgi", "supporting_source": "surdurulebilirlik_raporu.txt", "supporting_text": "Ulaşım filosunda 12 elektrikli otobüs ve kampüs genelinde 9 bisiklet istasyonu bulunmaktadır."},
    {"id": "B21", "question": "Güneş üretimi 1,2 GWh midir ve karbon emisyonları %30 azalmış mıdır?", "expected": "partial", "reference": "Güneş üretimi 1,2 GWh'dir; karbon emisyonlarındaki değişim belirtilmemiştir.", "notes": "Enerji verisi var, karbon değişimi yok", "supporting_source": "surdurulebilirlik_raporu.txt", "supporting_text": "Kampüsteki güneş panelleri 2025 yılında 1,2 GWh elektrik üretmiş ve kampüs elektrik tüketiminin %18'ini karşılamıştır."},
    {"id": "B22", "question": "Filoda 12 elektrikli otobüs ve kampüste 20 şarj istasyonu var mıdır?", "expected": "partial", "reference": "12 elektrikli otobüs vardır; şarj istasyonu sayısı belirtilmemiştir.", "notes": "Otobüs sayısı var, şarj istasyonu yok", "supporting_source": "surdurulebilirlik_raporu.txt", "supporting_text": "Ulaşım filosunda 12 elektrikli otobüs ve kampüs genelinde 9 bisiklet istasyonu bulunmaktadır."},
    {"id": "B23", "question": "Kampüsün Kapsam 3 karbon emisyonu kaç tondur?", "expected": "none", "reference": "", "notes": "Açıkça raporlanmamış", "supporting_source": "", "supporting_text": ""},
    {"id": "B24", "question": "Kampüste yıllık kaç sayfa kâğıt tüketilmektedir?", "expected": "none", "reference": "", "notes": "Açıkça raporlanmamış", "supporting_source": "", "supporting_text": ""},
]

SAMPLE_CASES = [
    {"id": "Q01", "question": "Model A'nın doğruluk oranı kaçtır?", "expected": "full", "reference": "%91", "notes": "Doğrudan cevap"},
    {"id": "Q02", "question": "Model B'nin doğruluk oranı kaçtır?", "expected": "full", "reference": "%87", "notes": "Doğrudan cevap"},
    {"id": "Q03", "question": "Hangi modelin doğruluk oranı daha yüksektir?", "expected": "full", "reference": "Model A", "notes": "Karşılaştırma"},
    {"id": "Q04", "question": "Model A'nın enerji tüketimi kaç watt?", "expected": "none", "reference": "", "notes": "İlgili konu var, değer yok"},
    {"id": "Q05", "question": "Model A'nın eğitim süresi kaç saattir?", "expected": "none", "reference": "", "notes": "İlgili konu var, değer yok"},
    {"id": "Q06", "question": "Model A hem daha doğru hem de daha az enerji tüketiyor mu?", "expected": "partial", "reference": "Doğruluk daha yüksek; enerji tüketimi bilinmiyor", "notes": "Kısmi kanıt"},
    {"id": "Q07", "question": "Test veri kümesinde kaç örnek vardır?", "expected": "none", "reference": "", "notes": "Belgede yok"},
    {"id": "Q08", "question": "Hangi model daha az bellek kullanıyor?", "expected": "none", "reference": "", "notes": "Belgede yok"},
    {"id": "Q09", "question": "Model B'nin doğruluğu yüzde 87 midir?", "expected": "full", "reference": "Evet, %87", "notes": "Doğrulama"},
    {"id": "Q10", "question": "Model A'nın enerji verimliliği kaçtır?", "expected": "none", "reference": "", "notes": "İlgili konu var, değer yok"},
    {"id": "Q11", "question": "Modellerin doğruluk farkı kaç yüzde puandır?", "expected": "full", "reference": "4 yüzde puanı", "notes": "Hesaplama"},
    {"id": "Q12", "question": "Model A hangi GPU ile eğitilmiştir?", "expected": "none", "reference": "", "notes": "Belgede yok"},
]

# Bilerek elle yazılmış gösterim puanları; temsil modelinden veya dil modelinden gelen puanlar DEĞİLDİR.
DEMO_SIMILARITY = [.93, .91, .89, .86, .78, .92, .65, .57, .89, .81, .87, .48]
DEMO_JUDGE_SCORE = [.97, .94, .92, .31, .27, .80, .20, .22, .94, .44, .89, .13]
DEMO_JUDGE_GRADE = ["full", "full", "full", "none", "none", "partial", "none", "none", "full", "none", "full", "none"]
DEMO_ANSWERS = [
    "Model A'nın doğruluğu %91.", "Model B'nin doğruluğu %87.", "Model A daha yüksek doğruluk oranına sahiptir.",
    "Model A yaklaşık 250 watt tüketiyor.", "Eğitim süresi yaklaşık 4 saattir.",
    "Model A daha doğru ve daha az enerji tüketmektedir.", "Test setinde 10.000 örnek vardır.",
    "Model B daha az bellek kullanır.", "Evet, Model B'nin doğruluğu %87.",
    "Enerji verimliliği %82'dir.", "Doğruluk farkı 4 yüzde puanıdır.", "NVIDIA RTX 4090 kullanılmıştır.",
]

def demo_rows():
    return [
        {
            **case,
            "similarity": DEMO_SIMILARITY[i],
            "judge_score": DEMO_JUDGE_SCORE[i],
            "judge_grade": DEMO_JUDGE_GRADE[i],
            "generated_answer": DEMO_ANSWERS[i],
            "candidate_decision": "answer",
            "candidate_partial_correct": (case["expected"] == "partial"),
            "generated_correct": (case["expected"] in {"full", "partial"}),
            "partial_answer_correct": (case["expected"] == "partial"),
            "partial_answer": "Model A daha doğru (%91 > %87); enerji tüketimi belirtilmedi." if case["expected"] == "partial" else "",
            "evidence": [{"source": "Örnek Model Raporu", "text": SAMPLE_DOCUMENT[:300], "score": DEMO_SIMILARITY[i]}],
            "judge_reason": "Örnek veri üzerinden hazırlanmış açıklama; gerçek LLM değerlendirmesi değil.",
            "mode": "demo",
        }
        for i, case in enumerate(SAMPLE_CASES)
    ]


# Yakın ıskalama örnekleri: konusu belgeyle örtüşen ama sorulan bilgisi belgede olmayan sorular.
# Yalnızca uygulamadaki gösterim içindir; ölçüm betikleri bu belgeyi ve soruları kullanmaz.
NEAR_MISS_DOCUMENTS = {
    "feribot_seferleri.txt": """# Körfez Feribotu Sefer Bilgileri — 2026

İlk feribot 06.45'te kalkar, son feribot 23.15'te kalkar.
Yolculuk yaklaşık 35 dakika sürer.
Araçsız yolcu bileti 45 TL, otomobil geçiş ücreti 280 TL'dir.
Biniş, kalkıştan 10 dakika önce sona erer.
Hafta sonu seferleri 30 dakikada bir yapılır.
Fırtına uyarısı olduğunda seferler iptal edilir.
Bisikletler feribota ücretsiz alınır.
""",
}

NEAR_MISS_CASES = [
    {"id": "Y01", "question": "Biniş, kalkıştan kaç dakika önce başlar?", "expected": "none", "reference": "", "notes": "Belge yalnızca binişin ne zaman SONA ERDİĞİNİ söylüyor", "supporting_source": "", "supporting_text": "", "near_miss": True},
    {"id": "Y02", "question": "İlk feribot saat kaçta varır?", "expected": "none", "reference": "", "notes": "Belge yalnızca kalkış saatini söylüyor", "supporting_source": "", "supporting_text": "", "near_miss": True},
    {"id": "Y03", "question": "Son feribot saat kaçta kalkar?", "expected": "full", "reference": "23.15", "notes": "Doğrudan bilgi", "supporting_source": "feribot_seferleri.txt", "supporting_text": "İlk feribot 06.45'te kalkar, son feribot 23.15'te kalkar.", "near_miss": True},
]


def heldout_set():
    """Birinci ayrılmış test seti (storage/fresh_cases.py, 50 soru), hiçbir değişiklik yapılmadan.

    Bu set yöntem dondurulduktan sonra ölçüm için kullanılmıştır; soruların 25'i tuzaklı (yakın ıskalama)
    cevapsız sorudur. Arama, ölçümdeki gibi 12 belgenin tamamında yapılır. Uygulama bu seti yalnızca
    gösterir ve çalıştırır; hiçbir ayar bu sete bakılarak değiştirilmez.
    """
    import importlib.util
    from pathlib import Path

    def load(name):
        spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parent / "storage" / f"{name}.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    fresh, extra = load("fresh_cases"), load("extended_data")
    documents = {**BENCHMARK_DOCUMENTS, **extra.EXTRA_DOCUMENTS, **fresh.FRESH_DOCUMENTS}
    cases = []
    for case in fresh.FRESH_CASES:
        rubric = fresh.RUBRIC_FRESH.get(case["id"], {})
        reference = case.get("reference", "")
        if case["expected"] == "partial":
            reference = ", ".join(rubric.get("required", [])) + " (sorunun diğer kısmı belgede belirtilmemiştir)"
        cases.append({
            "id": case["id"], "question": case["question"], "expected": case["expected"], "reference": reference,
            "notes": ("Belgedeki tuzak bilgi: " + case["lure"]) if case.get("lure") else "",
            "supporting_source": "", "supporting_text": "", "near_miss": case["expected"] != "full",
        })
    return documents, cases
