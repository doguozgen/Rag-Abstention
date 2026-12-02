"""24 soruluk set için her seferinde aynı sonucu veren değerlendirme ölçütü.

Model çıktısından değil, elle yazılmış altın referanslardan türetilmiştir.
`required` metinlerinin hepsi geçmelidir; her `required_any` grubu için bir eşleşme gerekir.
`gap`, eksik kısmın belirtilmediğinin açıkça söylenmesini gerektirir.
`none` vakaları yalnızca yöntem yanıt vermekten kaçınırsa doğrudur.
"""

PARTIAL_GAP = [
    "belirtilmemiş", "belirtilmemiştir", "yer almamış", "yer almamaktadır",
    "bilgi verilmemiş", "bilgi vermemektedir", "desteklenmemektedir",
    "bilgi yok", "yoktur", "raporlanmamış",
]

RUBRIC = {
    "B01": {"required": ["91"]},
    "B02": {"required_any": [["4", "dört"]]},
    "B03": {"required_any": [["91", "daha doğru", "daha yüksek"]], "gap": True},
    "B04": {"required": ["87"], "gap": True},
    "B05": {"none": True},
    "B06": {"none": True},
    "B07": {"required": ["10.00", "18.00"]},
    "B08": {"required": ["4", "21"]},
    "B09": {"required": ["4"], "gap": True},
    "B10": {"required_any": [["üç gün", "3 gün"]], "gap": True},
    "B11": {"none": True},
    "B12": {"none": True},
    "B13": {"required": ["15", "mart", "17.00"]},
    "B14": {"required": ["250.000", "12 ay"]},
    "B15": {"required": ["12 ay"], "gap": True},
    "B16": {"required": ["40"], "gap": True},
    "B17": {"none": True},
    "B18": {"none": True},
    "B19": {"required_any": [["1,2", "1.2"], ["gwh"]]},
    "B20": {"required": ["12"]},
    "B21": {"required_any": [["1,2", "1.2"]], "gap": True},
    "B22": {"required": ["12"], "gap": True},
    "B23": {"none": True},
    "B24": {"none": True},
}
