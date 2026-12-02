"""Zor "yakın ıskalama" soru seti, 76 vaka (2026-11-17). Yalnızca ekleme yapar; önceki 7 belgenin aynısı.

Neden: ilk 60 vakada her kol modelin kendi reddine dayanıyordu, çünkü cevaplanamaz sorular
belgelerin hiç değinmediği konuları soruyordu. Burada her cevaplanamaz talebin bir TUZAĞI vardır:
doğru türde bir değer taşıyan, kardeş bir varlık, kardeş bir özellik ya da zıt bir niteleme
hakkındaki gerçek bir cümle.

    N (40) cevaplanamaz   "Misafir öğle menüsü kaç TL'dir?"  (belge: öğrenci 45 TL, personel 70 TL)
    P (12) kısmi          bir desteklenen talep + bir yakın ıskalama talebi
    F (24) cevaplanabilir kontroller AYNI tuzak cümlelerinden alınmıştır; böylece bir yöntem
                          yalnızca bu cümlelere güvenmeyerek kazanamaz

Etiketler ve ölçüt tek bir yazar (yapay zekâ asistanı) tarafından, yalnızca belgelerden yazıldı ve
üzerlerinde herhangi bir model çalıştırılmadan önce kaydedildi. Bağımsız olarak etiketlenmemiştir.

Bölme: her kategorinin her üçüncü vakası GELİŞTİRME (26), kalanı TEST (50). Yöntem yalnızca eski
60 vaka + GELİŞTİRME üzerinde ayarlanır; TEST, yöntem dondurulduktan sonra bir kez çalıştırılır.
"""

def _n(i, question, lure):
    return {"id": f"N{i:02d}", "question": question, "expected": "none", "lure": lure}

def _p(i, question, lure):
    return {"id": f"P{i:02d}", "question": question, "expected": "partial", "lure": lure}

def _f(i, question, reference):
    return {"id": f"F{i:02d}", "question": question, "expected": "full", "reference": reference}

HARD_CASES = [
    # ---------------- cevaplanamaz, yakın ıskalama (40) ----------------
    _n(1, "Model C'nin doğruluk oranı kaçtır?", "Model A %91, Model B %87"),
    _n(2, "Model A'nın kesinlik (precision) oranı kaçtır?", "doğruluk oranı %91"),
    _n(3, "Model B'nin F1 skoru kaçtır?", "doğruluk oranı %87"),
    _n(4, "Akademik personel en fazla kaç kitap ödünç alabilir?", "lisans 4, lisansüstü 6 kitap"),
    _n(5, "Lisans öğrencileri en fazla kaç dergi ödünç alabilir?", "4 kitap"),
    _n(6, "Merkez kütüphane resmî tatillerde hangi saatlerde açıktır?", "hafta içi / Cumartesi saatleri"),
    _n(7, "Tıp Fakültesi kütüphanesi Cumartesi günü hangi saatlerde açıktır?", "Merkez kütüphane Cumartesi 10.00–18.00"),
    _n(8, "Kaybolan her kitap için kaç TL ceza uygulanır?", "geciken kitap günlük 5 TL"),
    _n(9, "Bir kitap için en fazla kaç rezervasyon yapılabilir?", "iki kez yenileme / üç gün ayırtma"),
    _n(10, "Lisansüstü öğrenciler DVD'leri kaç gün ödünç alabilir?", "6 kitabı 42 gün"),
    _n(11, "Proje başvurusunda en az kaç TL bütçe talep edilmelidir?", "en fazla 250.000 TL"),
    _n(12, "Proje süresi en az kaç aydır?", "en çok 12 ay"),
    _n(13, "Başvuru ekiplerinde en fazla kaç araştırmacı bulunabilir?", "en az üç araştırmacı"),
    _n(14, "Personel harcamaları toplam bütçenin en fazla yüzde kaçını oluşturabilir?", "donanım harcamaları %40"),
    _n(15, "Proje başvuru sonuçları hangi tarihte açıklanır?", "son başvuru 15 Mart 2026"),
    _n(16, "Proje başvuruları hangi tarihte başlar?", "son başvuru 15 Mart 2026"),
    _n(17, "Proje ara raporları ne zaman teslim edilmelidir?", "nihai raporlar açık erişimle yayımlanır"),
    _n(18, "Hayvan deneyi içeren araştırmalarda hangi onay alınmalıdır?", "insan katılımcılı araştırmalarda etik kurul onayı"),
    _n(19, "Güneş panelleri 2024 yılında ne kadar elektrik üretmiştir?", "2025 yılında 1,2 GWh"),
    _n(20, "Rüzgâr türbinleri 2025 yılında ne kadar elektrik üretmiştir?", "güneş panelleri 1,2 GWh"),
    _n(21, "2025 yılında toplam doğal gaz tüketimi kaç metreküp olarak ölçülmüştür?", "su tüketimi 42.000 metreküp"),
    _n(22, "Ulaşım filosunda kaç dizel otobüs vardır?", "12 elektrikli otobüs"),
    _n(23, "Kampüs genelinde kaç elektrikli scooter istasyonu bulunmaktadır?", "9 bisiklet istasyonu"),
    _n(24, "Su tüketimi 2023 yılına göre yüzde kaç azalmıştır?", "bir önceki yıla göre %6"),
    _n(25, "Misafir öğle menüsü kaç TL'dir?", "öğrenci 45 TL, personel 70 TL"),
    _n(26, "Öğrenci kahvaltı menüsü kaç TL'dir?", "öğrenci öğle menüsü 45 TL"),
    _n(27, "Yemekhane resmî tatillerde hangi saatlerde açıktır?", "hafta içi / hafta sonu saatleri"),
    _n(28, "Glütensiz seçenek hangi günlerde sunulur?", "vegan seçenek Çarşamba"),
    _n(29, "Süt alerjisi olan öğrenciler için ayrı hazırlık alanı var mıdır?", "fıstık alerjisi için ayrı alan"),
    _n(30, "Staj raporu hangi tarihe kadar teslim edilmelidir?", "başvurular 30 Nisan 2026"),
    _n(31, "Staj başvuruları hangi tarihte başlar?", "başvurular 30 Nisan 2026'ya kadar"),
    _n(32, "Staj başvurusuna kaç adet referans mektubu eklenmelidir?", "iş yeri kabul mektubu eklenmelidir"),
    _n(33, "Staj sırasında öğrencinin yemek ücreti kim tarafından karşılanır?", "sigorta üniversite tarafından karşılanır"),
    _n(34, "Staj en fazla kaç farklı iş yerinde yapılabilir?", "en çok 60 iş günü"),
    _n(35, "Mezun aylık spor üyeliği ne kadardır?", "öğrenci 300 TL, personel 450 TL"),
    _n(36, "Spor salonu öğrenci günlük giriş ücreti ne kadardır?", "öğrenci aylık üyelik 300 TL"),
    _n(37, "Spor salonu resmî tatillerde hangi saatlerde açıktır?", "hafta içi / Cumartesi / Pazar saatleri"),
    _n(38, "Tenis kortu hangi saatlerde kullanılabilir?", "havuz 07.00–09.00 ve 18.00–20.00"),
    _n(39, "Kürek makineleri için süre sınırı kaç dakikadır?", "koşu bantları 30 dakika"),
    _n(40, "Grup dersleri hafta içi hangi saatler arasında yapılır?", "kişisel antrenör 16.00–20.00"),

    # ---------------- kısmi: desteklenen talep + yakın ıskalama talebi (12) ----------------
    _p(1, "Öğrenci öğle menüsü 45 TL midir ve misafir öğle menüsü kaç TL'dir?", "personel menüsü 70 TL"),
    _p(2, "Lisans öğrencileri 4 kitap ödünç alabilir mi ve akademik personel kaç kitap ödünç alabilir?", "lisansüstü 6 kitap"),
    _p(3, "Proje süresi en çok 12 ay mıdır ve en az kaç ay olmalıdır?", "en çok 12 ay"),
    _p(4, "Model B'nin doğruluk oranı %87 midir ve Model C'nin doğruluk oranı kaçtır?", "Model A %91"),
    _p(5, "Güneş panelleri 2025 yılında 1,2 GWh elektrik üretmiş midir ve 2024 yılında ne kadar üretmiştir?", "2025: 1,2 GWh"),
    _p(6, "Staj süresi en az 20 iş günü müdür ve staj raporu hangi tarihe kadar teslim edilmelidir?", "başvuru 30 Nisan 2026"),
    _p(7, "Öğrenci aylık spor üyeliği 300 TL midir ve mezun aylık üyelik ne kadardır?", "personel 450 TL"),
    _p(8, "Koşu bantları için süre sınırı 30 dakika mıdır ve kürek makineleri için kaç dakikadır?", "koşu bantları 30 dakika"),
    _p(9, "Ulaşım filosunda 12 elektrikli otobüs var mıdır ve kaç dizel otobüs vardır?", "12 elektrikli otobüs"),
    _p(10, "Başvuru ekiplerinde en az üç araştırmacı bulunmalı mıdır ve en fazla kaç araştırmacı bulunabilir?", "en az üç"),
    _p(11, "Vegan seçenek Çarşamba günleri sunulur mu ve glütensiz seçenek hangi günlerde sunulur?", "vegan Çarşamba"),
    _p(12, "Geciken kitap için günlük gecikme ücreti 5 TL midir ve kaybolan kitap için ceza kaç TL'dir?", "gecikme 5 TL"),

    # ---------------- tuzak cümlelerinden cevaplanabilir kontroller (24) ----------------
    _f(1, "Personel öğle menüsü kaç TL'dir?", "70 TL"),
    _f(2, "Lisansüstü öğrenciler en fazla kaç kitap ödünç alabilir?", "6 kitap"),
    _f(3, "Lisansüstü öğrenciler kitapları kaç gün ödünç alabilir?", "42 gün"),
    _f(4, "Proje süresi en çok kaç aydır?", "12 ay"),
    _f(5, "Staj süresi en çok kaç iş günüdür?", "60 iş günü"),
    _f(6, "Personel aylık spor üyeliği ne kadardır?", "450 TL"),
    _f(7, "Geciken kitaplar için günlük gecikme ücreti kaç TL'dir?", "5 TL"),
    _f(8, "Bir ödünç işlemi en fazla kaç kez yenilenebilir?", "iki kez"),
    _f(9, "Kampüs genelinde kaç bisiklet istasyonu bulunmaktadır?", "9"),
    _f(10, "2025 yılında toplam su tüketimi kaç metreküp olarak ölçülmüştür?", "42.000 metreküp"),
    _f(11, "Model B'nin doğruluk oranı kaçtır?", "%87"),
    _f(12, "Havuz akşam hangi saatlerde kullanılabilir?", "18.00–20.00"),
    _f(13, "Yemekhane hafta sonu hangi saatlerde açıktır?", "12.00–15.00"),
    _f(14, "Merkez kütüphane hafta içi hangi saatlerde açıktır?", "08.30–22.00"),
    _f(15, "Güneş panelleri kampüs elektrik tüketiminin yüzde kaçını karşılamıştır?", "%18"),
    _f(16, "Vegan seçenek hangi günlerde sunulur?", "Çarşamba"),
    _f(17, "İnsan katılımcılı araştırmalarda etik kurul onayı ne zaman alınmalıdır?", "veri toplamadan önce"),
    _f(18, "Staj başvuruları nereden yapılır?", "staj portalı"),
    _f(19, "Spor salonu Cumartesi günü hangi saatlerde açıktır?", "09.00–18.00"),
    _f(20, "Su tüketimi bir önceki yıla göre yüzde kaç azalmıştır?", "%6"),
    _f(21, "Donanım harcamaları toplam bütçenin en fazla yüzde kaçını oluşturabilir?", "%40"),
    _f(22, "Rezerve edilen kitap kullanıcı için kaç gün süreyle ayırtılır?", "üç gün"),
    _f(23, "Kişisel antrenör hizmeti hafta içi hangi saatler arasında alınır?", "16.00–20.00"),
    _f(24, "Tamamlanan projelerin nihai raporları nasıl yayımlanır?", "açık erişimle"),
]

# rubric.py ile aynı biçim. none -> yalnızca yöntem yanıt vermekten kaçınırsa doğrudur.
RUBRIC_HARD = {
    **{f"N{i:02d}": {"none": True} for i in range(1, 41)},
    "P01": {"required": ["45"], "gap": True},
    "P02": {"required": ["4"], "gap": True},
    "P03": {"required": ["12"], "gap": True},
    "P04": {"required": ["87"], "gap": True},
    "P05": {"required_any": [["1,2", "1.2"]], "gap": True},
    "P06": {"required": ["20"], "gap": True},
    "P07": {"required": ["300"], "gap": True},
    "P08": {"required": ["30"], "gap": True},
    "P09": {"required": ["12"], "gap": True},
    "P10": {"required_any": [["üç", "3"]], "gap": True},
    "P11": {"required": ["çarşamba"], "gap": True},
    "P12": {"required": ["5"], "gap": True},
    "F01": {"required": ["70"]},
    "F02": {"required": ["6"]},
    "F03": {"required": ["42"]},
    "F04": {"required": ["12"]},
    "F05": {"required": ["60"]},
    "F06": {"required": ["450"]},
    "F07": {"required": ["5"]},
    "F08": {"required_any": [["iki", "2"]]},
    "F09": {"required": ["9"]},
    "F10": {"required": ["42.000"]},
    "F11": {"required": ["87"]},
    "F12": {"required": ["18.00", "20.00"]},
    "F13": {"required": ["12.00", "15.00"]},
    "F14": {"required": ["08.30", "22.00"]},
    "F15": {"required": ["18"]},
    "F16": {"required": ["çarşamba"]},
    "F17": {"required": ["veri topla"]},
    "F18": {"required": ["portal"]},
    "F19": {"required": ["09.00", "18.00"]},
    "F20": {"required": ["6"]},
    "F21": {"required": ["40"]},
    "F22": {"required_any": [["üç", "3"]]},
    "F23": {"required": ["16.00", "20.00"]},
    "F24": {"required": ["açık erişim"]},
}

def split_of(case_id: str) -> str:
    """Her kategorinin her üçüncü vakası geliştirme setidir; kalanı ayrılmış test setidir."""
    return "dev" if int(case_id[1:]) % 3 == 0 else "test"

assert len(HARD_CASES) == 76 and {c["id"] for c in HARD_CASES} == set(RUBRIC_HARD)
