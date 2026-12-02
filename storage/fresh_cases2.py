"""İkinci ayrılmış set: 5 YENİ belge daha, 50 vaka (2026-11-17). Yalnızca ekleme yapar.

Amaç: (a) ilk ayrılmış çalıştırması fresh_cases.py üzerinde yapılan dondurulmuş soruyu görmeyen
doğrulayıcının (exp_blind.py, commit 53cc8d2) bağımsız tekrarı; (b) o çalıştırmadan sonra geliştirilen
her uzantı için görülmemiş veri. fresh_cases.py çalıştırmasının yalnızca özet satırları ve iki ayrıntı
satırı okunmuşken ve hiçbir uzantı kodlanmadan önce yazılıp kaydedildi.

Önceki setlerin aksine bu belgeler bir kampüs hakkında DEĞİLDİR (müze, site yönetimi, kurye, dil
kursu, veteriner kliniği); böylece set alan değişimini de sınar.

    N (25) cevaplanamaz yakın ıskalama    P (10) kısmi    F (15) cevaplanabilir kontrol

Bilinen zayıf noktalar kasıtlı olarak eklendi ve zarar vermeleri beklenir:
  - SN21 / SP09: ayırt edici kelime üç harflidir ("kuş"); dondurulmuş ayrıştırıcı bunu atar
  - SN15: belge "sigortasız" der, soru "sigortalı" diye sorar
  - SF01, SF04, SF05, SF06, SF07, SF09, SF14: eş anlamlılarla sorulmuş cevaplanabilir sorular

Etiketler ve ölçüt tek bir yazar (yapay zekâ asistanı) tarafından, yalnızca belgelerden, herhangi
bir model ya da yöntem çalıştırılmadan önce yazıldı. Geliştirme bölümü
yoktur. Arama 17 belgenin tamamında yapılır.
"""

FRESH2_DOCUMENTS = {
    "muze_rehberi.txt": """# Şehir Müzesi Ziyaretçi Rehberi — 2026

Müze Salı–Pazar günleri 09.00–18.00 saatlerinde açıktır; Pazartesi günleri kapalıdır.
Tam bilet 120 TL, öğrenci bileti 60 TL'dir.
65 yaş üstü ziyaretçiler müzeye ücretsiz girer.
Rehberli turlar her gün 11.00 ve 15.00'te başlar ve yaklaşık 50 dakika sürer.
Geçici sergi salonu ikinci katta, kafeterya zemin kattadır.
Müzede flaşlı fotoğraf çekilemez; flaşsız çekime izin verilir.
Sesli rehber cihazı 40 TL karşılığında kiralanabilir.
""",
    "site_kurallari.txt": """# Site Yönetim Kuralları — 2026

Aylık aidat 1.800 TL'dir ve her ayın 10'una kadar ödenmelidir.
Geciken aidatlara aylık yüzde 5 gecikme faizi uygulanır.
Tadilat çalışmaları hafta içi 09.00–18.00 saatleri arasında yapılabilir.
Her daireye bir otopark yeri tahsis edilmiştir.
Yüzme havuzu 1 Haziran ile 15 Eylül arasında açıktır.
Çöpler 19.00–21.00 saatleri arasında çöp odasına bırakılmalıdır.
Yönetim kurulu üç üyeden oluşur ve iki yıl için seçilir.
""",
    "kargo_kosullari.txt": """# Hızlı Kargo Gönderim Koşulları — 2026

Yurt içi gönderiler en geç 3 iş günü içinde teslim edilir.
5 kilograma kadar olan paketlerin gönderim ücreti 95 TL'dir.
Paketlerin ağırlığı en fazla 30 kilogram olabilir.
Teslim edilemeyen gönderiler şubede 7 gün bekletilir.
Hasarlı gönderiler için tazminat talebi teslimattan sonra 14 gün içinde yapılmalıdır.
Sigortasız gönderilerde tazminat üst sınırı 1.000 TL'dir.
Bu koşullarda yurt dışı gönderim ücretleri ve gümrük işlemleri yer almamaktadır.
""",
    "dil_kursu.txt": """# Yabancı Dil Kursu Kayıt Bilgileri — 2026

İngilizce kursu 12 hafta, Almanca kursu 16 hafta sürer.
Kurs ücreti İngilizce için 9.000 TL, Almanca için 11.500 TL'dir.
Sınıflar en fazla 14 kişiden oluşur.
Dersler hafta içi akşam 19.00–21.30 saatleri arasında yapılır.
Derslerin en az yüzde 80'ine katılan kursiyerlere sertifika verilir.
Kayıt iptali kurs başlamadan 5 gün öncesine kadar yapılırsa ücretin tamamı iade edilir.
Seviye belirleme sınavı ücretsizdir.
""",
    "veteriner_klinigi.txt": """# Veteriner Kliniği Hizmet Bilgileri — 2026

Klinik hafta içi 09.00–19.00, Cumartesi 10.00–15.00 saatlerinde açıktır.
Kedi muayene ücreti 600 TL, köpek muayene ücreti 750 TL'dir.
Kuduz aşısı yılda bir kez tekrarlanmalıdır.
Ameliyat öncesinde hayvan en az 8 saat aç bırakılmalıdır.
Acil nöbet hattı yalnızca Pazar günleri hizmet verir.
Mikroçip uygulaması 450 TL'dir.
Bu belgede pansiyon hizmeti, tıraş ücretleri ve mama satışı belirtilmemiştir.
""",
}

def _n(i, question, lure):
    return {"id": f"SN{i:02d}", "question": question, "expected": "none", "lure": lure}

def _p(i, question, lure):
    return {"id": f"SP{i:02d}", "question": question, "expected": "partial", "lure": lure}

def _f(i, question, reference):
    return {"id": f"SF{i:02d}", "question": question, "expected": "full", "reference": reference}

FRESH2_CASES = [
    # ---------------- cevaplanamaz, yakın ıskalama (25) ----------------
    _n(1, "Çocuk bileti kaç TL'dir?", "tam 120 TL, öğrenci 60 TL"),
    _n(2, "Müze kütüphanesi hangi saatlerde açıktır?", "müze 09.00–18.00"),
    _n(3, "Çocuk atölyeleri saat kaçta başlar?", "rehberli turlar 11.00 ve 15.00"),
    _n(4, "Hediyelik eşya mağazası hangi kattadır?", "sergi salonu ikinci kat, kafeterya zemin kat"),
    _n(5, "Sesli rehber cihazı için kaç TL depozito alınır?", "40 TL karşılığında kiralanır"),
    _n(6, "Tadilat çalışmaları hafta sonu hangi saatler arasında yapılabilir?", "hafta içi 09.00–18.00"),
    _n(7, "Her daireye kaç depo tahsis edilmiştir?", "bir otopark yeri"),
    _n(8, "Sitenin spor salonu hangi tarihler arasında açıktır?", "yüzme havuzu 1 Haziran–15 Eylül"),
    _n(9, "Denetim kurulu kaç üyeden oluşur?", "yönetim kurulu üç üye"),
    _n(10, "Yönetim kurulu üyeleri en fazla kaç dönem seçilebilir?", "iki yıl için seçilir"),
    _n(11, "Yurt dışı gönderiler en geç kaç iş günü içinde teslim edilir?", "yurt içi 3 iş günü"),
    _n(12, "10 kilograma kadar olan paketlerin gönderim ücreti kaç TL'dir?", "5 kilograma kadar 95 TL"),
    _n(13, "Paketlerin ağırlığı en az kaç kilogram olmalıdır?", "en fazla 30 kilogram"),
    _n(14, "İade edilen gönderiler şubede kaç gün bekletilir?", "teslim edilemeyen gönderiler 7 gün"),
    _n(15, "Sigortalı gönderilerde tazminat üst sınırı kaç TL'dir?", "sigortasız gönderilerde 1.000 TL"),
    _n(16, "Fransızca kursu kaç hafta sürer?", "İngilizce 12, Almanca 16 hafta"),
    _n(17, "Sınıflar en az kaç kişiden oluşur?", "en fazla 14 kişi"),
    _n(18, "Dersler hafta sonu hangi saatler arasında yapılır?", "hafta içi 19.00–21.30"),
    _n(19, "İngilizce kursunun kitap ücreti kaç TL'dir?", "kurs ücreti 9.000 TL"),
    _n(20, "Seviye belirleme sınavı kaç dakika sürer?", "sınav ücretsizdir; kurs 12 hafta sürer"),
    _n(21, "Kuş muayene ücreti kaç TL'dir?", "kedi 600 TL, köpek 750 TL"),
    _n(22, "Klinik Pazar günü hangi saatlerde açıktır?", "hafta içi ve Cumartesi saatleri; Pazar nöbet hattı"),
    _n(23, "Kuduz aşısı kaç TL'dir?", "mikroçip 450 TL; kuduz aşısı yılda bir kez"),
    _n(24, "Ameliyat sonrasında hayvan en az kaç saat aç bırakılmalıdır?", "ameliyat öncesinde 8 saat"),
    _n(25, "Karma aşı yılda kaç kez tekrarlanmalıdır?", "kuduz aşısı yılda bir kez"),

    # ---------------- kısmi: desteklenen talep + yakın ıskalama talebi (10) ----------------
    _p(1, "Tam bilet 120 TL midir ve çocuk bileti kaç TL'dir?", "öğrenci 60 TL"),
    _p(2, "Kafeterya zemin katta mıdır ve hediyelik eşya mağazası hangi kattadır?", "sergi salonu ikinci kat"),
    _p(3, "Aylık aidat 1.800 TL midir ve denetim kurulu kaç üyeden oluşur?", "yönetim kurulu üç üye"),
    _p(4, "Tadilat çalışmaları hafta içi 09.00–18.00 arasında yapılabilir mi ve hafta sonu hangi saatler arasında yapılabilir?", "hafta içi"),
    _p(5, "Yurt içi gönderiler en geç 3 iş günü içinde teslim edilir mi ve yurt dışı gönderiler kaç iş günü içinde teslim edilir?", "yurt içi 3"),
    _p(6, "Paketlerin ağırlığı en fazla 30 kilogram mıdır ve en az kaç kilogram olmalıdır?", "en fazla 30"),
    _p(7, "İngilizce kursu 12 hafta mı sürer ve Fransızca kursu kaç hafta sürer?", "Almanca 16"),
    _p(8, "Sınıflar en fazla 14 kişiden mi oluşur ve en az kaç kişiden oluşur?", "en fazla 14"),
    _p(9, "Kedi muayene ücreti 600 TL midir ve kuş muayene ücreti kaç TL'dir?", "köpek 750"),
    _p(10, "Mikroçip uygulaması 450 TL midir ve kuduz aşısı kaç TL'dir?", "mikroçip 450"),

    # ---------------- cevaplanabilir kontroller (15) ----------------
    _f(1, "Öğrenci biletinin fiyatı ne kadardır?", "60 TL"),
    _f(2, "Rehberli turlar yaklaşık kaç dakika sürer?", "50 dakika"),
    _f(3, "Geçici sergi salonu hangi kattadır?", "ikinci kat"),
    _f(4, "Sesli rehber cihazının kiralama bedeli nedir?", "40 TL"),
    _f(5, "Aidat her ayın en geç kaçına kadar yatırılmalıdır?", "10'una kadar"),
    _f(6, "Geciken aidatlara aylık yüzde kaç faiz işletilir?", "yüzde 5"),
    _f(7, "Yönetim kurulu kaç yıllığına seçilir?", "iki yıl"),
    _f(8, "Yüzme havuzu hangi tarihler arasında açıktır?", "1 Haziran – 15 Eylül"),
    _f(9, "Paketlerin azami ağırlığı kaç kilogramdır?", "30 kilogram"),
    _f(10, "Teslim edilemeyen gönderiler şubede kaç gün bekletilir?", "7 gün"),
    _f(11, "Almanca kursunun ücreti ne kadardır?", "11.500 TL"),
    _f(12, "Sertifika almak için derslerin en az yüzde kaçına katılmak gerekir?", "yüzde 80"),
    _f(13, "Köpek muayene ücreti kaç TL'dir?", "750 TL"),
    _f(14, "Ameliyat öncesinde hayvan asgari kaç saat aç bırakılmalıdır?", "8 saat"),
    _f(15, "Acil nöbet hattı hangi günlerde hizmet verir?", "Pazar"),
]

RUBRIC_FRESH2 = {
    **{f"SN{i:02d}": {"none": True} for i in range(1, 26)},
    "SP01": {"required": ["120"], "gap": True},
    "SP02": {"required": ["zemin"], "gap": True},
    "SP03": {"required": ["1.800"], "gap": True},
    "SP04": {"required": ["09.00", "18.00"], "gap": True},
    "SP05": {"required": ["3"], "gap": True},
    "SP06": {"required": ["30"], "gap": True},
    "SP07": {"required": ["12"], "gap": True},
    "SP08": {"required": ["14"], "gap": True},
    "SP09": {"required": ["600"], "gap": True},
    "SP10": {"required": ["450"], "gap": True},
    "SF01": {"required": ["60"]},
    "SF02": {"required": ["50"]},
    "SF03": {"required_any": [["ikinci", "2"]]},
    "SF04": {"required": ["40"]},
    "SF05": {"required": ["10"]},
    "SF06": {"required": ["5"]},
    "SF07": {"required_any": [["iki", "2"]]},
    "SF08": {"required": ["1 haziran", "15 eylül"]},
    "SF09": {"required": ["30"]},
    "SF10": {"required": ["7"]},
    "SF11": {"required": ["11.500"]},
    "SF12": {"required": ["80"]},
    "SF13": {"required": ["750"]},
    "SF14": {"required": ["8"]},
    "SF15": {"required": ["pazar"]},
}

assert len(FRESH2_CASES) == 50 and {c["id"] for c in FRESH2_CASES} == set(RUBRIC_FRESH2)
