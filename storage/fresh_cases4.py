"""Dördüncü ayrılmış set: 5 YENİ ve daha yoğun belge, 50 vaka (2026-11-17). Yalnızca ekleme yapar.

Amaç: kör kanonik çerçeve yöntemi (exp_frame.py, arşivde) için görülmemiş veri. O yöntem yalnızca dev60 /
hard-dev üzerinde ayarlanırken, bu sette hiçbir sonuç yokken yazıldı ve üzerinde herhangi bir model
çalıştırılmadan önce kaydedildi.

Güçlü modellerin de hata yapabilmesi için 1-3. setlerden kasıtlı olarak daha zordur:
  - belgeler daha uzundur (11-12 cümle) ve tek bir noktada farklılaşan eşli bilgilerle doludur
    (konut / işyeri, hafta içi / hafta sonu, kiracı / ev sahibi, teorik / direksiyon,
    kapalı / açık havuz, en erken / en geç);
  - yakın ıskalama soruları belgenin ifadesini neredeyse aynen kopyalar ve tek bir noktayı değiştirir;
  - cevaplanabilir kontroller başka sözcüklerle ifade edilmiştir (en çok / en fazla, asgari / en az,
    tekrar verilir / yeniden açılır, kaça alınır / TL'dir).

Etiketler ve ölçüt tek bir yazar (yapay zekâ asistanı) tarafından, yalnızca belgelerden yazıldı.
Geliştirme bölümü yoktur. Arama 27 belgenin tamamında yapılır.
"""

FRESH4_DOCUMENTS = {
    "su_aboneligi.txt": """# Belediye Su Aboneliği Yönetmeliği — 2026

Konut aboneliği için güvence bedeli 600 TL, işyeri aboneliği için 1.800 TL'dir.
Abonelik başvurusu en geç 5 iş günü içinde sonuçlandırılır.
Sayaçlar her ayın ilk haftasında okunur.
Fatura, okuma tarihinden itibaren en geç 15 gün içinde ödenmelidir.
Süresinde ödenmeyen faturalara aylık %3 gecikme zammı uygulanır.
Ödenmeyen fatura nedeniyle su bağlantısı, son ödeme tarihinden 30 gün sonra kesilir.
Kesilen su, borç ödendikten sonra 24 saat içinde yeniden açılır.
Yeniden açma ücreti konutlarda 150 TL, işyerlerinde 300 TL'dir.
Planlı kesintiler en az 48 saat önceden duyurulur.
Aboneliğin kapatılması için sayacın son okumasının yapılması gerekir.
Güvence bedeli abonelik kapatıldığında iade edilir.
Bu yönetmelikte kanalizasyon bağlantı ücretleri yer almamaktadır.
""",
    "hastane_ziyaret.txt": """# Şehir Hastanesi Ziyaret ve Refakat Kuralları — 2026

Servis ziyaretleri hafta içi 13.00–15.00 ve 18.00–20.00 saatleri arasında yapılır.
Yoğun bakım ziyareti günde bir kez, en fazla 10 dakika süreyle yapılabilir.
Her hastaya aynı anda en fazla 2 ziyaretçi kabul edilir.
12 yaşından küçük çocuklar servislere ziyaretçi olarak alınmaz.
Refakatçi kartı danışma bankosundan 50 TL karşılığında alınır.
Refakatçi kartı kaybedilirse yenisi 100 TL'dir.
Her hasta için yalnızca bir refakatçi kalabilir.
Refakatçiye günde üç öğün yemek verilir.
Randevular en erken 15 gün öncesinden alınabilir.
Randevuya 15 dakikadan fazla geç kalan hastanın randevusu iptal edilir.
Kan alma birimi sabah 07.30'da açılır ve öğleden sonra 16.00'da kapanır.
Hasta yakınlarına bilgi yalnızca sorumlu hekim tarafından verilir.
""",
    "spor_kulubu.txt": """# Sahil Spor Kulübü Üyelik Koşulları — 2026

Bireysel yıllık üyelik 12.000 TL, aile yıllık üyeliği 20.000 TL'dir.
Aile üyeliği en fazla 4 kişiyi kapsar.
18 yaşından küçük üyeler için yıllık üyelik %40 indirimlidir.
Üyelik ücreti en fazla 6 taksitle ödenebilir.
Tenis kortları üyelere saatlik 250 TL karşılığında kiralanır.
Kort rezervasyonu en erken 7 gün önceden yapılabilir.
Rezervasyon iptali en geç 24 saat önceden bildirilmelidir.
Kapalı yüzme havuzu her gün 06.30'da açılır ve 22.30'da kapanır.
Açık yüzme havuzu yalnızca Haziran ve Eylül ayları arasında kullanılabilir.
Misafir girişi kişi başı 400 TL'dir ve her üye ayda en fazla 3 misafir getirebilir.
Üyelik dondurma yılda en fazla 2 ay süreyle yapılabilir.
Kişisel antrenör ücretleri bu belgede yer almamaktadır.
""",
    "kira_sozlesmesi.txt": """# Konut Kira Sözleşmesi Özel Koşulları — 2026

Aylık kira bedeli 18.000 TL'dir ve her ayın 5'ine kadar ödenir.
Depozito iki aylık kira bedeli tutarındadır.
Depozito, sözleşme sona erdiğinde hasar tespitinden sonra 30 gün içinde iade edilir.
Kira artışı yılda bir kez, sözleşme yenileme tarihinde yapılır.
Aidat kiracı tarafından, emlak vergisi ev sahibi tarafından ödenir.
Küçük onarımlar kiracıya, çatı ve tesisat onarımları ev sahibine aittir.
Kiracı, sözleşmeyi en az 2 ay önceden yazılı bildirimle feshedebilir.
Ev sahibi konutu ziyaret etmek için en az 24 saat önceden haber vermelidir.
Evcil hayvan beslenmesine yalnızca ev sahibinin yazılı izniyle izin verilir.
Konutta en fazla 4 kişi ikamet edebilir.
Sözleşme süresi 1 yıldır.
""",
    "surucu_kursu.txt": """# Sürücü Kursu Eğitim ve Sınav Bilgileri — 2026

B sınıfı ehliyet kursu ücreti 22.000 TL, A2 sınıfı kurs ücreti 15.000 TL'dir.
Teorik eğitim 34 saat, direksiyon eğitimi 16 saattir.
Teorik sınav e-sınav merkezinde yapılır ve 50 sorudan oluşur.
Teorik sınavı geçmek için en az 35 doğru cevap gerekir.
Teorik sınav hakkı 4'tür.
Direksiyon sınavı ücreti 1.900 TL'dir ve her girişte ayrıca ödenir.
Direksiyon sınavına en erken teorik sınavı geçtikten 15 gün sonra girilebilir.
Kursa kayıt için en az 17 yaşında olmak gerekir.
Kurs ücreti en fazla 3 taksitle ödenebilir.
Derslere en az %80 devam zorunludur.
Sağlık raporu kayıt sırasında teslim edilmelidir.
""",
}

def _n(i, question, lure):
    return {"id": f"VN{i:02d}", "question": question, "expected": "none", "lure": lure}

def _p(i, question, lure):
    return {"id": f"VP{i:02d}", "question": question, "expected": "partial", "lure": lure}

def _f(i, question, reference):
    return {"id": f"VF{i:02d}", "question": question, "expected": "full", "reference": reference}

FRESH4_CASES = [
    # ---------------- cevaplanamaz, yakın ıskalama (25) ----------------
    _n(1, "Abonelik başvurusu en erken kaç iş günü içinde sonuçlandırılır?", "en geç 5 iş günü"),
    _n(2, "Kanalizasyon bağlantı ücreti kaç TL'dir?", "explicitly absent"),
    _n(3, "Süresinde ödenmeyen faturalara günlük yüzde kaç gecikme zammı uygulanır?", "aylık %3"),
    _n(4, "Su bağlantısı kesilmeden kaç gün önce aboneye bildirim yapılır?", "son ödemeden 30 gün sonra kesilir"),
    _n(5, "Planlı kesintiler en fazla kaç saat sürer?", "48 saat önceden duyurulur"),
    _n(6, "Yeniden açma ücreti kamu kurumlarında kaç TL'dir?", "konut 150, işyeri 300"),
    _n(7, "Yoğun bakım ziyareti en az kaç dakika sürmelidir?", "en fazla 10 dakika"),
    _n(8, "Servis ziyaretleri hafta sonu hangi saatler arasında yapılır?", "hafta içi saatleri"),
    _n(9, "Kaybedilen refakatçi kartının yenisi kaç günde verilir?", "yenisi 100 TL"),
    _n(10, "Ziyaretçi kartı kaç TL'dir?", "refakatçi kartı 50 TL"),
    _n(11, "Randevular en geç kaç gün öncesinden alınabilir?", "en erken 15 gün"),
    _n(12, "Kan alma birimi öğle arasında saat kaçta kapanır?", "16.00'da kapanır"),
    _n(13, "Bireysel aylık üyelik kaç TL'dir?", "bireysel yıllık 12.000"),
    _n(14, "Aile üyeliği en az kaç kişiyi kapsar?", "en fazla 4"),
    _n(15, "65 yaşından büyük üyeler için yıllık üyelik yüzde kaç indirimlidir?", "18 yaşından küçük %40"),
    _n(16, "Squash kortları üyelere saatlik kaç TL karşılığında kiralanır?", "tenis 250"),
    _n(17, "Kort rezervasyonu en geç kaç gün önceden yapılabilir?", "en erken 7 gün; iptal en geç 24 saat"),
    _n(18, "Açık yüzme havuzu saat kaçta açılır?", "kapalı havuz 06.30"),
    _n(19, "Her üye ayda en fazla kaç misafiri ücretsiz getirebilir?", "3 misafir, kişi başı 400 TL"),
    _n(20, "Emlak vergisi her ayın kaçına kadar ödenir?", "kira 5'ine kadar"),
    _n(21, "Ev sahibi sözleşmeyi en az kaç ay önceden yazılı bildirimle feshedebilir?", "kiracı 2 ay"),
    _n(22, "Kira artışı yılda en fazla yüzde kaç olabilir?", "yılda bir kez"),
    _n(23, "Direksiyon sınavı kaç sorudan oluşur?", "teorik 50 soru"),
    _n(24, "Direksiyon sınavı hakkı kaçtır?", "teorik sınav hakkı 4"),
    _n(25, "Teorik sınav ücreti kaç TL'dir?", "direksiyon sınavı 1.900"),

    # ---------------- kısmi: desteklenen talep + yakın ıskalama talebi (10) ----------------
    _p(1, "Konut aboneliği için güvence bedeli 600 TL midir ve kamu kurumu aboneliği için kaç TL'dir?", "işyeri 1.800"),
    _p(2, "Sayaçlar ne zaman okunur ve okuma ücreti kaç TL'dir?", "yeniden açma ücreti"),
    _p(3, "Servis ziyaretleri hafta içi hangi saatlerde yapılır ve hafta sonu hangi saatlerde yapılır?", "hafta içi"),
    _p(4, "Refakatçi kartı kaç TL'dir ve ziyaretçi kartı kaç TL'dir?", "refakatçi 50"),
    _p(5, "Kan alma birimi saat kaçta açılır ve röntgen birimi saat kaçta açılır?", "kan alma 07.30"),
    _p(6, "Aile yıllık üyeliği kaç TL'dir ve aile aylık üyeliği kaç TL'dir?", "yıllık 20.000"),
    _p(7, "Kapalı yüzme havuzu saat kaçta kapanır ve açık yüzme havuzu saat kaçta kapanır?", "kapalı 22.30"),
    _p(8, "Aylık kira bedeli kaç TL'dir ve aidat kaç TL'dir?", "aidat kiracı öder"),
    _p(9, "Kiracı sözleşmeyi en az kaç ay önceden bildirimle feshedebilir ve ev sahibi en az kaç ay önceden bildirimle feshedebilir?", "kiracı 2 ay"),
    _p(10, "Teorik sınav kaç sorudan oluşur ve direksiyon sınavı kaç dakika sürer?", "50 soru"),

    # ---------------- cevaplanabilir kontroller, başka sözcüklerle (15) ----------------
    _f(1, "İşyeri abonelerinden alınan güvence bedeli ne kadardır?", "1.800 TL"),
    _f(2, "Borç ödendikten sonra kesilen su en geç ne kadar sürede tekrar verilir?", "24 saat"),
    _f(3, "Gecikme zammı oranı aylık yüzde kaçtır?", "%3"),
    _f(4, "Planlı kesintiler en az kaç saat önce duyurulur?", "48 saat"),
    _f(5, "Yoğun bakımdaki hastalar günde kaç kez ziyaret edilebilir?", "bir kez"),
    _f(6, "Bir hastanın yanında aynı anda en çok kaç ziyaretçi bulunabilir?", "2"),
    _f(7, "Kaybedilen refakatçi kartının yerine yenisi kaça alınır?", "100 TL"),
    _f(8, "Randevu en erken kaç gün önceden alınabilir?", "15 gün"),
    _f(9, "Kan alma birimi öğleden sonra saat kaçta kapanır?", "16.00"),
    _f(10, "Tenis kortunun saatlik kira bedeli nedir?", "250 TL"),
    _f(11, "Kort rezervasyonu iptal edilecekse en geç kaç saat önceden bildirilmelidir?", "24 saat"),
    _f(12, "Kapalı havuz sabah saat kaçta hizmete açılır?", "06.30"),
    _f(13, "Konutta en çok kaç kişi yaşayabilir?", "4"),
    _f(14, "Teorik sınavda başarılı olmak için asgari kaç doğru gerekir?", "35"),
    _f(15, "Direksiyon sınavına girmek için teorik sınavdan sonra en erken kaç gün beklemek gerekir?", "15 gün"),
]

RUBRIC_FRESH4 = {
    **{f"VN{i:02d}": {"none": True} for i in range(1, 26)},
    "VP01": {"required": ["600"], "gap": True},
    "VP02": {"required": ["ilk hafta"], "gap": True},
    "VP03": {"required": ["13.00", "15.00"], "gap": True},
    "VP04": {"required": ["50"], "gap": True},
    "VP05": {"required": ["07.30"], "gap": True},
    "VP06": {"required": ["20.000"], "gap": True},
    "VP07": {"required": ["22.30"], "gap": True},
    "VP08": {"required": ["18.000"], "gap": True},
    "VP09": {"required": ["2"], "gap": True},
    "VP10": {"required": ["50"], "gap": True},
    "VF01": {"required": ["1.800"]},
    "VF02": {"required": ["24"]},
    "VF03": {"required": ["3"]},
    "VF04": {"required": ["48"]},
    "VF05": {"required": ["bir kez"]},
    "VF06": {"required": ["2"]},
    "VF07": {"required": ["100"]},
    "VF08": {"required": ["15"]},
    "VF09": {"required": ["16.00"]},
    "VF10": {"required": ["250"]},
    "VF11": {"required": ["24"]},
    "VF12": {"required": ["06.30"]},
    "VF13": {"required": ["4"]},
    "VF14": {"required": ["35"]},
    "VF15": {"required": ["15"]},
}

assert len(FRESH4_CASES) == 50 and {c["id"] for c in FRESH4_CASES} == set(RUBRIC_FRESH4)
