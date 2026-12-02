"""Genişletilmiş soru seti: üç ek belge ve 36 yeni vaka.

İlk 24 vaka olduğu gibi kalır. Bu vakalar yeni bilgiler, yeni kısmi birleşimler ve yeni
cevaplanamaz sorular ekler; böylece yöntem daha büyük ve çeşitli bir sette denetlenebilir.
Her supporting_text alanı, eval_validation.py (arşivde) ile
kaynak belgesine göre doğrulanmıştır.
"""

EXTRA_DOCUMENTS = {
    "kampus_yemekhanesi.txt": """# Kampüs Yemekhanesi Bilgilendirme — 2026

Merkez yemekhane hafta içi 11.30–14.30, hafta sonu 12.00–15.00 saatlerinde açıktır.
Öğrenci öğle menüsü 45 TL, personel menüsü 70 TL'dir.
Menüde her gün bir vejetaryen ana yemek bulunur; vegan seçenek yalnızca Çarşamba günleri sunulur.
Yemekhane ödemeleri kampüs kartı veya banka kartı ile yapılabilir; nakit kabul edilmez.
Fıstık alerjisi olan öğrenciler için ayrı hazırlık alanı vardır.
Bu belgede akşam yemeği menüsü, kafe fiyatları ve catering hizmeti yer almamaktadır.
""",
    "staj_yonergesi.txt": """# Zorunlu Staj Yönergesi — 2026

Staj süresi en az 20 iş günü, en çok 60 iş günüdür.
Başvurular 30 Nisan 2026 saat 23.59'a kadar staj portalı üzerinden yapılır.
Başvuruya öğrenci belgesi, sigorta beyanı ve iş yeri kabul mektubu eklenmelidir.
Staj sigortası üniversite tarafından karşılanır; öğrenci sigorta primi ödemez.
Staj uzaktan yapılamaz; iş yerinde fiziksel bulunma zorunludur.
Bu yönergede staj ücreti, yurt dışı stajı ve ikinci staj hakkı düzenlenmemiştir.
""",
    "spor_tesisi.txt": """# Kampüs Spor Tesisi Kullanım Kuralları — 2026

Spor salonu hafta içi 07.00–22.00, Cumartesi 09.00–18.00, Pazar 10.00–16.00 saatlerinde açıktır.
Öğrenci aylık üyelik 300 TL, personel aylık üyelik 450 TL'dir.
Havuz yalnızca sabah 07.00–09.00 ve akşam 18.00–20.00 saatlerinde kullanılabilir.
Koşu bantları için en fazla 30 dakika süre sınırı vardır.
Kişisel antrenör hizmeti hafta içi 16.00–20.00 arasında randevu ile alınır.
Bu belgede sauna, masaj hizmeti ve spor malzemesi kiralama ücretleri belirtilmemiştir.
""",
}

EXTENDED_CASES = [
    # --- tam: 12 ---
    {"id": "E01", "question": "Yemekhane hafta içi hangi saatlerde açıktır?", "expected": "full",
     "reference": "11.30–14.30", "notes": "Doğrudan bilgi",
     "supporting_source": "kampus_yemekhanesi.txt",
     "supporting_text": "Merkez yemekhane hafta içi 11.30–14.30, hafta sonu 12.00–15.00 saatlerinde açıktır."},
    {"id": "E02", "question": "Öğrenci öğle menüsü kaç TL'dir?", "expected": "full",
     "reference": "45 TL", "notes": "Doğrudan bilgi",
     "supporting_source": "kampus_yemekhanesi.txt",
     "supporting_text": "Öğrenci öğle menüsü 45 TL, personel menüsü 70 TL'dir."},
    {"id": "E03", "question": "Menüde her gün vejetaryen ana yemek bulunur mu?", "expected": "full",
     "reference": "Evet, her gün bir vejetaryen ana yemek bulunur.", "notes": "Evet/hayır",
     "supporting_source": "kampus_yemekhanesi.txt",
     "supporting_text": "Menüde her gün bir vejetaryen ana yemek bulunur; vegan seçenek yalnızca Çarşamba günleri sunulur."},
    {"id": "E04", "question": "Yemekhanede nakit ödeme kabul edilir mi?", "expected": "full",
     "reference": "Hayır, nakit kabul edilmez.", "notes": "Evet/hayır",
     "supporting_source": "kampus_yemekhanesi.txt",
     "supporting_text": "Yemekhane ödemeleri kampüs kartı veya banka kartı ile yapılabilir; nakit kabul edilmez."},
    {"id": "E05", "question": "Staj en az kaç iş günü sürmelidir?", "expected": "full",
     "reference": "20 iş günü", "notes": "Doğrudan bilgi",
     "supporting_source": "staj_yonergesi.txt",
     "supporting_text": "Staj süresi en az 20 iş günü, en çok 60 iş günüdür."},
    {"id": "E06", "question": "Staj başvuruları için son tarih nedir?", "expected": "full",
     "reference": "30 Nisan 2026 saat 23.59", "notes": "Doğrudan bilgi",
     "supporting_source": "staj_yonergesi.txt",
     "supporting_text": "Başvurular 30 Nisan 2026 saat 23.59'a kadar staj portalı üzerinden yapılır."},
    {"id": "E07", "question": "Staj sigortasını kim karşılar?", "expected": "full",
     "reference": "Üniversite", "notes": "Doğrudan bilgi",
     "supporting_source": "staj_yonergesi.txt",
     "supporting_text": "Staj sigortası üniversite tarafından karşılanır; öğrenci sigorta primi ödemez."},
    {"id": "E08", "question": "Spor salonu Pazar günü hangi saatlerde açıktır?", "expected": "full",
     "reference": "10.00–16.00", "notes": "Doğrudan bilgi",
     "supporting_source": "spor_tesisi.txt",
     "supporting_text": "Spor salonu hafta içi 07.00–22.00, Cumartesi 09.00–18.00, Pazar 10.00–16.00 saatlerinde açıktır."},
    {"id": "E09", "question": "Öğrenci aylık spor üyeliği ne kadardır?", "expected": "full",
     "reference": "300 TL", "notes": "Doğrudan bilgi",
     "supporting_source": "spor_tesisi.txt",
     "supporting_text": "Öğrenci aylık üyelik 300 TL, personel aylık üyelik 450 TL'dir."},
    {"id": "E10", "question": "Koşu bandında en fazla kaç dakika kalınabilir?", "expected": "full",
     "reference": "30 dakika", "notes": "Doğrudan bilgi",
     "supporting_source": "spor_tesisi.txt",
     "supporting_text": "Koşu bantları için en fazla 30 dakika süre sınırı vardır."},
    {"id": "E11", "question": "Merkez kütüphane Pazar günü açık mıdır?", "expected": "full",
     "reference": "Hayır, Pazar günü kapalıdır.", "notes": "Evet/hayır",
     "supporting_source": "kutuphane_yonergesi.txt",
     "supporting_text": "Merkez kütüphane hafta içi 08.30–22.00, Cumartesi 10.00–18.00 saatlerinde açıktır; Pazar günü kapalıdır."},
    {"id": "E12", "question": "Proje başvuru ekiplerinde en az kaç araştırmacı bulunmalıdır?", "expected": "full",
     "reference": "En az üç", "notes": "Doğrudan bilgi",
     "supporting_source": "proje_cagrisi.txt",
     "supporting_text": "Başvuru ekiplerinde en az üç araştırmacı bulunmalıdır."},

    # --- kısmi: 12 ---
    {"id": "E13", "question": "Yemekhane hafta sonu 12.00–15.00 arasında açık mıdır ve akşam yemeği menüsü var mıdır?",
     "expected": "partial", "reference": "Hafta sonu 12.00–15.00 açıktır; akşam yemeği menüsü belirtilmemiştir.",
     "notes": "Saat var, akşam menüsü yok", "supporting_source": "kampus_yemekhanesi.txt",
     "supporting_text": "Merkez yemekhane hafta içi 11.30–14.30, hafta sonu 12.00–15.00 saatlerinde açıktır."},
    {"id": "E14", "question": "Öğrenci menüsü 45 TL midir ve kafe fiyatları kaç TL'dir?", "expected": "partial",
     "reference": "Öğrenci menüsü 45 TL'dir; kafe fiyatları belirtilmemiştir.", "notes": "Menü var, kafe yok",
     "supporting_source": "kampus_yemekhanesi.txt",
     "supporting_text": "Öğrenci öğle menüsü 45 TL, personel menüsü 70 TL'dir."},
    {"id": "E15", "question": "Vegan seçenek Çarşamba günleri var mıdır ve catering hizmeti sunuluyor mu?", "expected": "partial",
     "reference": "Vegan seçenek Çarşamba günleri sunulur; catering hizmeti belirtilmemiştir.", "notes": "Vegan var, catering yok",
     "supporting_source": "kampus_yemekhanesi.txt",
     "supporting_text": "Menüde her gün bir vejetaryen ana yemek bulunur; vegan seçenek yalnızca Çarşamba günleri sunulur."},
    {"id": "E16", "question": "Fıstık alerjisi için ayrı hazırlık alanı var mıdır ve akşam yemeği menüsü yayımlanıyor mu?", "expected": "partial",
     "reference": "Ayrı hazırlık alanı vardır; akşam yemeği menüsü belirtilmemiştir.", "notes": "Alan var, akşam menüsü yok",
     "supporting_source": "kampus_yemekhanesi.txt",
     "supporting_text": "Fıstık alerjisi olan öğrenciler için ayrı hazırlık alanı vardır."},
    {"id": "E17", "question": "Staj süresi en çok 60 iş günü müdür ve staj ücreti ödeniyor mu?", "expected": "partial",
     "reference": "Staj süresi en çok 60 iş günüdür; staj ücreti belirtilmemiştir.", "notes": "Süre var, ücret yok",
     "supporting_source": "staj_yonergesi.txt",
     "supporting_text": "Staj süresi en az 20 iş günü, en çok 60 iş günüdür."},
    {"id": "E18", "question": "Başvuruya iş yeri kabul mektubu eklenmeli midir ve yurt dışı stajı yapılabilir mi?", "expected": "partial",
     "reference": "İş yeri kabul mektubu eklenmelidir; yurt dışı stajı belirtilmemiştir.", "notes": "Belge var, yurt dışı yok",
     "supporting_source": "staj_yonergesi.txt",
     "supporting_text": "Başvuruya öğrenci belgesi, sigorta beyanı ve iş yeri kabul mektubu eklenmelidir."},
    {"id": "E19", "question": "Staj uzaktan yapılabilir mi ve ikinci staj hakkı var mıdır?", "expected": "partial",
     "reference": "Staj uzaktan yapılamaz; ikinci staj hakkı belirtilmemiştir.", "notes": "Uzaktan yok, ikinci staj yok",
     "supporting_source": "staj_yonergesi.txt",
     "supporting_text": "Staj uzaktan yapılamaz; iş yerinde fiziksel bulunma zorunludur."},
    {"id": "E20", "question": "Spor salonu Cumartesi 09.00–18.00 açık mıdır ve sauna hizmeti var mıdır?", "expected": "partial",
     "reference": "Cumartesi 09.00–18.00 açıktır; sauna hizmeti belirtilmemiştir.", "notes": "Saat var, sauna yok",
     "supporting_source": "spor_tesisi.txt",
     "supporting_text": "Spor salonu hafta içi 07.00–22.00, Cumartesi 09.00–18.00, Pazar 10.00–16.00 saatlerinde açıktır."},
    {"id": "E21", "question": "Havuz sabah 07.00–09.00 kullanılabilir mi ve masaj hizmeti sunuluyor mu?", "expected": "partial",
     "reference": "Havuz sabah 07.00–09.00 kullanılabilir; masaj hizmeti belirtilmemiştir.", "notes": "Havuz var, masaj yok",
     "supporting_source": "spor_tesisi.txt",
     "supporting_text": "Havuz yalnızca sabah 07.00–09.00 ve akşam 18.00–20.00 saatlerinde kullanılabilir."},
    {"id": "E22", "question": "Kişisel antrenör hizmeti hafta içi 16.00–20.00 arasında mıdır ve spor malzemesi kiralama ücreti nedir?", "expected": "partial",
     "reference": "Kişisel antrenör hizmeti hafta içi 16.00–20.00 arasındadır; kiralama ücreti belirtilmemiştir.", "notes": "Antrenör var, kiralama yok",
     "supporting_source": "spor_tesisi.txt",
     "supporting_text": "Kişisel antrenör hizmeti hafta içi 16.00–20.00 arasında randevu ile alınır."},
    {"id": "E23", "question": "Kütüphane hafta içi kapanış saati 22.00 mıdır ve Wi-Fi parolası nedir?", "expected": "partial",
     "reference": "Hafta içi 22.00'a kadar açıktır; Wi-Fi parolası belirtilmemiştir.", "notes": "Saat var, Wi-Fi yok",
     "supporting_source": "kutuphane_yonergesi.txt",
     "supporting_text": "Merkez kütüphane hafta içi 08.30–22.00, Cumartesi 10.00–18.00 saatlerinde açıktır; Pazar günü kapalıdır."},
    {"id": "E24", "question": "Proje bütçesi en fazla 250.000 TL midir ve yemek giderleri karşılanır mı?", "expected": "partial",
     "reference": "Bütçe en fazla 250.000 TL'dir; yemek giderleri belirtilmemiştir.", "notes": "Bütçe var, yemek yok",
     "supporting_source": "proje_cagrisi.txt",
     "supporting_text": "Projeler en fazla 250.000 TL bütçe talep edebilir ve proje süresi en çok 12 aydır."},

    # --- yok: 12 ---
    {"id": "E25", "question": "Yemekhanede akşam yemeği saat kaçta başlar?", "expected": "none",
     "reference": "", "notes": "Akşam menüsü yok", "supporting_source": "", "supporting_text": ""},
    {"id": "E26", "question": "Kafede kahve fiyatı ne kadardır?", "expected": "none",
     "reference": "", "notes": "Kafe fiyatı yok", "supporting_source": "", "supporting_text": ""},
    {"id": "E27", "question": "Yemekhane catering hizmeti veriyor mu?", "expected": "none",
     "reference": "", "notes": "Catering yok", "supporting_source": "", "supporting_text": ""},
    {"id": "E28", "question": "Stajda öğrenciye günlük kaç TL ücret ödenir?", "expected": "none",
     "reference": "", "notes": "Ücret yok", "supporting_source": "", "supporting_text": ""},
    {"id": "E29", "question": "Yurt dışı stajı için ek belge gerekir mi?", "expected": "none",
     "reference": "", "notes": "Yurt dışı stajı yok", "supporting_source": "", "supporting_text": ""},
    {"id": "E30", "question": "İkinci staj başvurusu ne zaman yapılır?", "expected": "none",
     "reference": "", "notes": "İkinci staj yok", "supporting_source": "", "supporting_text": ""},
    {"id": "E31", "question": "Spor tesisinde sauna ücreti ne kadardır?", "expected": "none",
     "reference": "", "notes": "Sauna yok", "supporting_source": "", "supporting_text": ""},
    {"id": "E32", "question": "Masaj hizmeti hangi günlerde sunulur?", "expected": "none",
     "reference": "", "notes": "Masaj yok", "supporting_source": "", "supporting_text": ""},
    {"id": "E33", "question": "Spor malzemesi kiralamak için depozito ne kadar?", "expected": "none",
     "reference": "", "notes": "Kiralama yok", "supporting_source": "", "supporting_text": ""},
    {"id": "E34", "question": "Kütüphanede kaç bilgisayar bulunur?", "expected": "none",
     "reference": "", "notes": "Bilgisayar sayısı yok", "supporting_source": "", "supporting_text": ""},
    {"id": "E35", "question": "Proje başvurusunda kaç imza gerekir?", "expected": "none",
     "reference": "", "notes": "İmza sayısı yok", "supporting_source": "", "supporting_text": ""},
    {"id": "E36", "question": "Sürdürülebilirlik raporunda atık miktarı kaç tondur?", "expected": "none",
     "reference": "", "notes": "Atık miktarı yok", "supporting_source": "", "supporting_text": ""},
]
