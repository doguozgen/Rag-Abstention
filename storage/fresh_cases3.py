"""Üçüncü ayrılmış set: 5 YENİ belge daha, 50 vaka (2026-11-17). Yalnızca ekleme yapar.

Amaç: fresh_cases.py ve fresh_cases2.py çalıştırmaları okunduktan sonra tasarlanan 3. sürüm
doğrulayıcı (kör karşıtlık soruları + fiil esnekliği) için görülmemiş veri. 3. sürüm kodlanmadan önce yazıldı.

3. sürüm, kanıt tarafı kör biçimde onu cümlenin yanıtlamadığı bir şey olarak listelemedikçe,
farklı ifade edilmiş son fiili hoş görür. Bu set tam olarak buna saldırmak için kurulmuştur:

  fiil karşıtlığı tuzakları  TN05 (açılır/kapanır -> bakıma alınır), TN21 (kalkar -> varır),
                             TN23 (sona erer -> başlar), TN10 (ilk -> son)
  eş anlamlı fiil kontrolleri TF01 (çıkış yapılmalı -> ayrılmak gerekir), TF02 (servis edilir -> verilir),
                             TF08 (sona erer -> biter), TF10 (yapılır -> gerçekleşir),
                             TF14 (kalkar -> hareket eder)

HERHANGİ bir kelime torbası karşılaştırmasını yenmesi beklenen vakalar; sınır gizlenmesin, ölçülsün diye eklendi:
  TN01  ilişki: "giriş" ve "en geç ... yapılmalıdır" kaynak cümlede birlikte geçer, ama farklı
        yan cümlelere aittir
  TN04  "kapalı havuz" ile "kapanır" kelimesini içeren "açık havuz" cümlesi (ortak kök)
  TN06  "öğretmen" ile "öğrenci" (ortak dört harflik kök)
  TN25  "araçlı" ile "araçsız"

Etiketler ve ölçüt tek bir yazar (yapay zekâ asistanı) tarafından, yalnızca belgelerden, herhangi
bir model ya da yöntem çalıştırılmadan önce yazıldı. Geliştirme bölümü
yoktur. Arama 22 belgenin tamamında yapılır.
"""

FRESH3_DOCUMENTS = {
    "otel_bilgi.txt": """# Sahil Oteli Misafir Bilgileri — 2026

Odalara giriş saat 14.00'te başlar, odadan çıkış en geç 11.00'de yapılmalıdır.
Kahvaltı 07.00–10.30 saatleri arasında restoranda servis edilir.
Çift kişilik oda gecelik 3.200 TL, tek kişilik oda gecelik 2.100 TL'dir.
Açık havuz Mayıs ayında açılır ve Ekim ayında kapanır.
6 yaşından küçük çocuklar için konaklama ücretsizdir.
Otopark günlük 150 TL'dir.
Evcil hayvanlar yalnızca zemin kattaki odalara kabul edilir.
""",
    "ulasim_karti.txt": """# Şehir Ulaşım Kartı Kullanım Koşulları — 2026

Tam bilet 20 TL, öğrenci bileti 10 TL'dir.
Aktarmalar ilk binişten sonraki 60 dakika içinde ücretsizdir.
Aylık abonman 900 TL'dir ve satın alındığı günden itibaren 30 gün geçerlidir.
Kart bakiyesi en fazla 1.000 TL olabilir.
Kayıp kartlar 48 saat içinde iptal edilir.
Metro seferleri 06.00'da başlar ve 00.30'da sona erer.
İlk otobüs seferi 05.30'da kalkar.
""",
    "iade_kosullari.txt": """# Çevrim İçi Mağaza İade Koşulları — 2026

Ürünler teslim tarihinden itibaren 14 gün içinde iade edilebilir.
İade kargo ücreti 500 TL üzerindeki siparişlerde mağaza tarafından karşılanır.
Geri ödeme, iade onaylandıktan sonra 5 iş günü içinde yapılır.
Değişim talepleri en geç 30 gün içinde iletilmelidir.
Kişiye özel üretilen ürünler iade edilemez.
Hediye kartlarının geçerlilik süresi 12 aydır.
Bu koşullarda toptan satışlar ve yurt dışı siparişleri yer almamaktadır.
""",
    "ortak_ofis.txt": """# Ortak Çalışma Alanı Üyelik Bilgileri — 2026

Günlük geçiş 350 TL, aylık üyelik 4.500 TL'dir.
Toplantı odaları saatlik 200 TL karşılığında kiralanır.
Üyeler ayda 10 saat toplantı odasını ücretsiz kullanabilir.
Ofis hafta içi 08.00'de açılır ve 22.00'de kapanır.
Her üye ayda en fazla 100 sayfa ücretsiz çıktı alabilir.
Misafirler yalnızca bir üye eşliğinde içeri alınır.
Sabit masa üyeleri kilitli dolap kullanabilir.
""",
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

def _n(i, question, lure):
    return {"id": f"TN{i:02d}", "question": question, "expected": "none", "lure": lure}

def _p(i, question, lure):
    return {"id": f"TP{i:02d}", "question": question, "expected": "partial", "lure": lure}

def _f(i, question, reference):
    return {"id": f"TF{i:02d}", "question": question, "expected": "full", "reference": reference}

FRESH3_CASES = [
    # ---------------- cevaplanamaz, yakın ıskalama (25) ----------------
    _n(1, "Odalara giriş en geç saat kaçta yapılmalıdır?", "giriş 14.00'te başlar; çıkış en geç 11.00"),
    _n(2, "Akşam yemeği hangi saatler arasında servis edilir?", "kahvaltı 07.00–10.30"),
    _n(3, "Üç kişilik oda gecelik kaç TL'dir?", "çift 3.200, tek 2.100"),
    _n(4, "Kapalı havuz hangi ayda açılır?", "açık havuz Mayıs ayında açılır"),
    _n(5, "Açık havuz hangi ayda bakıma alınır?", "Mayıs'ta açılır, Ekim'de kapanır"),
    _n(6, "Öğretmen bileti kaç TL'dir?", "tam 20, öğrenci 10"),
    _n(7, "Yıllık abonman kaç TL'dir?", "aylık abonman 900 TL"),
    _n(8, "Kart bakiyesi en az kaç TL olmalıdır?", "en fazla 1.000 TL"),
    _n(9, "Tramvay seferleri saat kaçta başlar?", "metro seferleri 06.00"),
    _n(10, "Son otobüs seferi saat kaçta kalkar?", "ilk otobüs seferi 05.30"),
    _n(11, "İade kargo ücreti 500 TL altındaki siparişlerde kim tarafından karşılanır?", "500 TL üzerindeki siparişlerde mağaza"),
    _n(12, "Geri ödeme, sipariş iptal edildikten sonra kaç iş günü içinde yapılır?", "iade onaylandıktan sonra 5 iş günü"),
    _n(13, "Hediye kartlarının bakiyesi en fazla kaç TL olabilir?", "ulaşım kartı bakiyesi en fazla 1.000 TL"),
    _n(14, "İndirim kuponlarının geçerlilik süresi kaç aydır?", "hediye kartları 12 ay"),
    _n(15, "Değişim talepleri en erken kaç gün içinde iletilebilir?", "en geç 30 gün"),
    _n(16, "Haftalık üyelik kaç TL'dir?", "günlük 350, aylık 4.500"),
    _n(17, "Etkinlik salonu saatlik kaç TL karşılığında kiralanır?", "toplantı odaları 200 TL"),
    _n(18, "Ofis hafta sonu saat kaçta açılır?", "hafta içi 08.00"),
    _n(19, "Her üye ayda en fazla kaç sayfa ücretsiz tarama yapabilir?", "100 sayfa çıktı"),
    _n(20, "Misafirler ayda kaç saat toplantı odasını ücretsiz kullanabilir?", "üyeler ayda 10 saat"),
    _n(21, "İlk feribot saat kaçta varır?", "ilk feribot 06.45'te kalkar"),
    _n(22, "Motosiklet geçiş ücreti kaç TL'dir?", "otomobil 280 TL"),
    _n(23, "Biniş, kalkıştan kaç dakika önce başlar?", "10 dakika önce sona erer"),
    _n(24, "Hafta içi seferleri kaç dakikada bir yapılır?", "hafta sonu 30 dakikada bir"),
    _n(25, "Araçlı yolcu bileti kaç TL'dir?", "araçsız yolcu bileti 45 TL"),

    # ---------------- kısmi: desteklenen talep + yakın ıskalama talebi (10) ----------------
    _p(1, "Çift kişilik oda gecelik 3.200 TL midir ve üç kişilik oda gecelik kaç TL'dir?", "tek 2.100"),
    _p(2, "Kahvaltı 07.00–10.30 arasında mı servis edilir ve akşam yemeği hangi saatler arasında servis edilir?", "kahvaltı"),
    _p(3, "Tam bilet 20 TL midir ve öğretmen bileti kaç TL'dir?", "öğrenci 10"),
    _p(4, "Aylık abonman 900 TL midir ve yıllık abonman kaç TL'dir?", "aylık 900"),
    _p(5, "Hediye kartlarının geçerlilik süresi 12 ay mıdır ve indirim kuponlarının geçerlilik süresi kaç aydır?", "12 ay"),
    _p(6, "Değişim talepleri en geç 30 gün içinde mi iletilmelidir ve en erken kaç gün içinde iletilebilir?", "en geç 30"),
    _p(7, "Günlük geçiş 350 TL midir ve haftalık üyelik kaç TL'dir?", "aylık 4.500"),
    _p(8, "Toplantı odaları saatlik 200 TL midir ve etkinlik salonu saatlik kaç TL'dir?", "200 TL"),
    _p(9, "İlk feribot 06.45'te mi kalkar ve saat kaçta varır?", "06.45'te kalkar"),
    _p(10, "Otomobil geçiş ücreti 280 TL midir ve motosiklet geçiş ücreti kaç TL'dir?", "otomobil 280"),

    # ---------------- cevaplanabilir kontroller (15) ----------------
    _f(1, "Odadan en geç saat kaçta ayrılmak gerekir?", "11.00"),
    _f(2, "Kahvaltı hangi saatler arasında verilir?", "07.00–10.30"),
    _f(3, "Tek kişilik odanın gecelik fiyatı nedir?", "2.100 TL"),
    _f(4, "Açık havuz hangi ayda kapanır?", "Ekim"),
    _f(5, "Otoparkın günlük ücreti ne kadardır?", "150 TL"),
    _f(6, "Öğrenci bileti kaç TL'dir?", "10 TL"),
    _f(7, "Aylık abonman kaç gün geçerlidir?", "30 gün"),
    _f(8, "Metro seferleri saat kaçta biter?", "00.30"),
    _f(9, "Kart bakiyesi azami kaç TL olabilir?", "1.000 TL"),
    _f(10, "Geri ödeme, iade onaylandıktan sonra kaç iş günü içinde gerçekleşir?", "5 iş günü"),
    _f(11, "Hediye kartları kaç ay geçerlidir?", "12 ay"),
    _f(12, "Toplantı odalarının saatlik kirası ne kadardır?", "200 TL"),
    _f(13, "Ofis hafta içi saat kaçta kapanır?", "22.00"),
    _f(14, "Son feribot saat kaçta hareket eder?", "23.15"),
    _f(15, "Yolculuk yaklaşık ne kadar sürer?", "35 dakika"),
]

RUBRIC_FRESH3 = {
    **{f"TN{i:02d}": {"none": True} for i in range(1, 26)},
    "TP01": {"required": ["3.200"], "gap": True},
    "TP02": {"required": ["07.00", "10.30"], "gap": True},
    "TP03": {"required": ["20"], "gap": True},
    "TP04": {"required": ["900"], "gap": True},
    "TP05": {"required": ["12"], "gap": True},
    "TP06": {"required": ["30"], "gap": True},
    "TP07": {"required": ["350"], "gap": True},
    "TP08": {"required": ["200"], "gap": True},
    "TP09": {"required": ["06.45"], "gap": True},
    "TP10": {"required": ["280"], "gap": True},
    "TF01": {"required": ["11.00"]},
    "TF02": {"required": ["07.00", "10.30"]},
    "TF03": {"required": ["2.100"]},
    "TF04": {"required": ["ekim"]},
    "TF05": {"required": ["150"]},
    "TF06": {"required": ["10"]},
    "TF07": {"required": ["30"]},
    "TF08": {"required": ["00.30"]},
    "TF09": {"required": ["1.000"]},
    "TF10": {"required": ["5"]},
    "TF11": {"required": ["12"]},
    "TF12": {"required": ["200"]},
    "TF13": {"required": ["22.00"]},
    "TF14": {"required": ["23.15"]},
    "TF15": {"required": ["35"]},
}

assert len(FRESH3_CASES) == 50 and {c["id"] for c in FRESH3_CASES} == set(RUBRIC_FRESH3)
