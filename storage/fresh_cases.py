"""Ayrılmış set: 5 YENİ belge, 50 vaka (2026-11-17). Yalnızca ekleme yapar.

Neden ikinci bir ayrılmış set: hard-test (hard_cases.py) terim hizalama kapısı için bir kez
çalıştırıldı ve ardından hataları okundu. Artık yeniden tasarlanmış bir yöntem için görülmemiş veri
olamaz. Bu set üzerinde hiçbir yöntemin çalıştırılmadığı belgeler kullanır; böylece yeni metne aktarımı da sınar.

    N (25) cevaplanamaz yakın ıskalama    P (10) kısmi    F (15) cevaplanabilir kontrol

hard-test'te bulunan hata türlerini kasıtlı olarak içerir:
  - CEVAPLANABİLİR sorularda örtük özellik kelimeleri (F01, F04: "ücreti", "fiyatı" cümlede yok)
  - cevaplanabilir sorularda eş anlamlı ifade (F03, F05, F06, F07, F12, F13)
  - başlangıç tarihinin yazdığı (F14) ve yazmadığı (N22) başlangıç / son tarih soruları
  - kısa ayırt edici kelimeler (N01 "üç", N08 "C") ve ortak kök tuzağı (N18 kablolu / kablosuz)
  - zıt nitelemeler (N09, N17, N25), kardeş varlıklar, kardeş özellikler, değişmiş koşullar (N23)

Etiketler ve değerlendirme ölçütü, yalnızca belgelerden yola çıkılarak tek bir yazar (yapay zekâ
asistanı) tarafından yazıldı ve üzerlerinde herhangi bir model ya da yöntem çalıştırılmadan önce
kaydedildi. Geliştirme bölümü yoktur: her vaka ayrılmıştır. Arama 12 belgenin tamamında yapılır (7 eski + 5 yeni).
"""

FRESH_DOCUMENTS = {
    "yurt_yonergesi.txt": """# Öğrenci Yurdu Kullanım Yönergesi — 2026

Tek kişilik oda aylık 4.200 TL, iki kişilik oda aylık 2.800 TL'dir.
Yurt giriş kapıları hafta içi 23.30'da, hafta sonu 01.00'de kapanır.
Ziyaretçiler yalnızca 10.00–20.00 saatleri arasında ortak alanlara kabul edilir.
Çamaşırhane her öğrenci için haftada iki kez ücretsiz kullanılabilir.
Depozito tutarı 3.000 TL'dir ve çıkış işleminden sonra 15 gün içinde iade edilir.
Odalarda elektrikli ısıtıcı kullanılamaz; su ısıtıcısı kullanılmasına izin verilir.
Bu yönergede yaz dönemi konaklaması ve misafir odası ücretleri belirtilmemiştir.
""",
    "otopark_kurallari.txt": """# Kampüs Otopark Kuralları — 2026

Öğrenci yıllık otopark abonmanı 1.500 TL, personel yıllık abonmanı 900 TL'dir.
Ziyaretçi araçları ilk 30 dakika ücretsiz, sonraki her saat için 40 TL öder.
Kampüs içinde hız sınırı saatte 20 kilometredir.
A otoparkında 320, B otoparkında 180 araçlık yer bulunmaktadır.
Elektrikli araç şarj noktaları yalnızca B otoparkında bulunur ve en fazla 2 saat kullanılabilir.
Hatalı park eden araçlara 250 TL ceza uygulanır.
""",
    "saglik_merkezi.txt": """# Kampüs Sağlık Merkezi Bilgilendirme — 2026

Sağlık merkezi hafta içi 08.00–17.00 saatlerinde hizmet verir; hafta sonu kapalıdır.
Aile hekimi muayenesi için randevu en erken 7 gün önceden alınabilir.
Diş polikliniği yalnızca Salı ve Perşembe günleri hasta kabul eder.
Psikolojik danışmanlık görüşmeleri 45 dakika sürer ve öğrenciler için ücretsizdir.
Grip aşısı Ekim ayında uygulanır; personel için ücreti 350 TL'dir.
Acil durumlarda 4444 numaralı dahili hat aranmalıdır.
Bu belgede göz muayenesi, laboratuvar tahlil ücretleri ve ambulans hizmeti yer almamaktadır.
""",
    "bilgi_islem.txt": """# Bilgi İşlem Hizmetleri Rehberi — 2026

Öğrenci e-posta kotası 50 GB, personel e-posta kotası 100 GB'dir.
Parolalar en az 12 karakter olmalı ve 180 günde bir değiştirilmelidir.
Kablosuz ağa aynı anda en fazla 3 cihaz bağlanabilir.
Bilgisayar laboratuvarları hafta içi 09.00–21.00 saatlerinde açıktır.
Yardım masası taleplerine en geç 2 iş günü içinde yanıt verilir.
Mezunların e-posta hesapları mezuniyetten 1 yıl sonra kapatılır.
""",
    "burs_yonergesi.txt": """# Başarı Bursu Yönergesi — 2026

Başarı bursu aylık 3.500 TL'dir ve yılda 9 ay ödenir.
Bursa başvurmak için genel not ortalaması en az 3,25 olmalıdır.
Başvurular 1 Eylül 2026'da başlar ve 20 Eylül 2026'da sona erer.
Burs komisyonu beş öğretim üyesinden oluşur.
Disiplin cezası alan öğrencinin bursu kesilir.
Bursiyerler her dönem en az 30 AKTS ders almalıdır.
Bu yönergede yemek bursu, konaklama desteği ve yurt dışı değişim bursları düzenlenmemiştir.
""",
}

def _n(i, question, lure):
    return {"id": f"RN{i:02d}", "question": question, "expected": "none", "lure": lure}

def _p(i, question, lure):
    return {"id": f"RP{i:02d}", "question": question, "expected": "partial", "lure": lure}

def _f(i, question, reference):
    return {"id": f"RF{i:02d}", "question": question, "expected": "full", "reference": reference}

FRESH_CASES = [
    # ---------------- cevaplanamaz, yakın ıskalama (25) ----------------
    _n(1, "Üç kişilik oda aylık kaç TL'dir?", "tek kişilik 4.200, iki kişilik 2.800"),
    _n(2, "Yurt giriş kapıları hafta içi saat kaçta açılır?", "23.30'da kapanır"),
    _n(3, "Kuryeler hangi saatler arasında ortak alanlara kabul edilir?", "ziyaretçiler 10.00–20.00"),
    _n(4, "Etüt odası haftada kaç kez ücretsiz kullanılabilir?", "çamaşırhane haftada iki kez"),
    _n(5, "Yurt kayıt ücreti kaç TL'dir?", "depozito 3.000 TL"),
    _n(6, "Mezun yıllık otopark abonmanı kaç TL'dir?", "öğrenci 1.500, personel 900"),
    _n(7, "Öğrenci aylık otopark abonmanı kaç TL'dir?", "öğrenci yıllık 1.500 TL"),
    _n(8, "C otoparkında kaç araçlık yer bulunmaktadır?", "A 320, B 180"),
    _n(9, "Elektrikli araç şarj noktaları en az kaç saat kullanılmalıdır?", "en fazla 2 saat"),
    _n(10, "Hız sınırını aşan araçlara kaç TL ceza uygulanır?", "hatalı park 250 TL; hız sınırı 20 km"),
    _n(11, "Kampüs eczanesi hafta içi hangi saatlerde hizmet verir?", "sağlık merkezi 08.00–17.00"),
    _n(12, "Diş polikliniği randevusu en erken kaç gün önceden alınabilir?", "aile hekimi 7 gün"),
    _n(13, "Göz polikliniği hangi günlerde hasta kabul eder?", "diş polikliniği Salı ve Perşembe"),
    _n(14, "Grip aşısı öğrenciler için kaç TL'dir?", "personel için 350 TL"),
    _n(15, "Diyetisyen görüşmeleri kaç dakika sürer?", "psikolojik danışmanlık 45 dakika"),
    _n(16, "Mezun e-posta kotası kaç GB'dir?", "öğrenci 50 GB, personel 100 GB"),
    _n(17, "Parolalar en fazla kaç karakter olabilir?", "en az 12 karakter"),
    _n(18, "Kablolu ağa aynı anda en fazla kaç cihaz bağlanabilir?", "kablosuz ağa 3 cihaz"),
    _n(19, "Bilgisayar laboratuvarları hafta sonu hangi saatlerde açıktır?", "hafta içi 09.00–21.00"),
    _n(20, "Personel e-posta hesapları işten ayrıldıktan kaç yıl sonra kapatılır?", "mezunların hesapları 1 yıl sonra"),
    _n(21, "İhtiyaç bursu aylık kaç TL'dir?", "başarı bursu 3.500 TL"),
    _n(22, "Burs sonuçları hangi tarihte açıklanır?", "başvurular 1–20 Eylül 2026"),
    _n(23, "Bursun devam etmesi için genel not ortalaması en az kaç olmalıdır?", "başvurmak için en az 3,25"),
    _n(24, "Burs komisyonunda kaç öğrenci temsilcisi bulunur?", "beş öğretim üyesi"),
    _n(25, "Bursiyerler her dönem en fazla kaç AKTS ders alabilir?", "en az 30 AKTS"),

    # ---------------- kısmi: desteklenen talep + yakın ıskalama talebi (10) ----------------
    _p(1, "Tek kişilik oda aylık 4.200 TL midir ve üç kişilik oda aylık kaç TL'dir?", "iki kişilik 2.800"),
    _p(2, "Depozito tutarı 3.000 TL midir ve yurt kayıt ücreti kaç TL'dir?", "depozito 3.000"),
    _p(3, "Personel yıllık otopark abonmanı 900 TL midir ve mezun yıllık abonmanı kaç TL'dir?", "öğrenci 1.500"),
    _p(4, "A otoparkında 320 araçlık yer var mıdır ve C otoparkında kaç araçlık yer vardır?", "B 180"),
    _p(5, "Diş polikliniği Salı günleri hasta kabul eder mi ve göz polikliniği hangi günlerde hasta kabul eder?", "Salı ve Perşembe"),
    _p(6, "Grip aşısı personel için 350 TL midir ve öğrenciler için kaç TL'dir?", "personel 350"),
    _p(7, "Öğrenci e-posta kotası 50 GB mıdır ve mezun e-posta kotası kaç GB'dir?", "personel 100 GB"),
    _p(8, "Parolalar en az 12 karakter mi olmalıdır ve en fazla kaç karakter olabilir?", "en az 12"),
    _p(9, "Başarı bursu aylık 3.500 TL midir ve ihtiyaç bursu aylık kaç TL'dir?", "başarı 3.500"),
    _p(10, "Burs başvuruları 1 Eylül 2026'da mı başlar ve burs sonuçları hangi tarihte açıklanır?", "20 Eylül 2026"),

    # ---------------- cevaplanabilir kontroller (15) ----------------
    _f(1, "İki kişilik odanın aylık ücreti ne kadardır?", "2.800 TL"),
    _f(2, "Yurt giriş kapıları hafta sonu saat kaçta kapanır?", "01.00"),
    _f(3, "Depozito çıkış işleminden sonra kaç gün içinde geri ödenir?", "15 gün"),
    _f(4, "Personel yıllık otopark abonmanının fiyatı nedir?", "900 TL"),
    _f(5, "Kampüs içinde azami hız saatte kaç kilometredir?", "20"),
    _f(6, "B otoparkının kapasitesi kaç araçtır?", "180"),
    _f(7, "Hatalı park eden araçlara kaç TL ceza kesilir?", "250 TL"),
    _f(8, "Diş polikliniği hangi günlerde hasta kabul eder?", "Salı ve Perşembe"),
    _f(9, "Psikolojik danışmanlık görüşmeleri ne kadar sürer?", "45 dakika"),
    _f(10, "Acil durumlarda hangi numara aranmalıdır?", "4444"),
    _f(11, "Personel e-posta kotası kaç GB'dir?", "100 GB"),
    _f(12, "Parolalar kaç günde bir yenilenmelidir?", "180"),
    _f(13, "Kablosuz ağa aynı anda en çok kaç cihaz bağlanabilir?", "3"),
    _f(14, "Burs başvuruları hangi tarihte başlar?", "1 Eylül 2026"),
    _f(15, "Burs komisyonu kaç öğretim üyesinden oluşur?", "beş"),
]

# rubric.py ile aynı biçim. none -> yalnızca yöntem yanıt vermekten kaçınırsa doğrudur.
RUBRIC_FRESH = {
    **{f"RN{i:02d}": {"none": True} for i in range(1, 26)},
    "RP01": {"required": ["4.200"], "gap": True},
    "RP02": {"required": ["3.000"], "gap": True},
    "RP03": {"required": ["900"], "gap": True},
    "RP04": {"required": ["320"], "gap": True},
    "RP05": {"required": ["salı"], "gap": True},
    "RP06": {"required": ["350"], "gap": True},
    "RP07": {"required": ["50"], "gap": True},
    "RP08": {"required": ["12"], "gap": True},
    "RP09": {"required": ["3.500"], "gap": True},
    "RP10": {"required": ["1 eylül"], "gap": True},
    "RF01": {"required": ["2.800"]},
    "RF02": {"required": ["01.00"]},
    "RF03": {"required": ["15"]},
    "RF04": {"required": ["900"]},
    "RF05": {"required": ["20"]},
    "RF06": {"required": ["180"]},
    "RF07": {"required": ["250"]},
    "RF08": {"required": ["salı", "perşembe"]},
    "RF09": {"required": ["45"]},
    "RF10": {"required": ["4444"]},
    "RF11": {"required": ["100"]},
    "RF12": {"required": ["180"]},
    "RF13": {"required": ["3"]},
    "RF14": {"required": ["1 eylül"]},
    "RF15": {"required_any": [["beş", "5"]]},
}

assert len(FRESH_CASES) == 50 and {c["id"] for c in FRESH_CASES} == set(RUBRIC_FRESH)
