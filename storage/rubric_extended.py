"""Genişletilmiş 36 vaka için her seferinde aynı sonucu veren değerlendirme ölçütü.

storage/rubric.py ile aynı biçim: gerekli değerler, isteğe
bağlı required_any grupları ve yanıtın
eksik kısmın belirtilmediğini söylemesi gerektiğinde gap=True. Bunları hiçbir model puanlamaz.
"""

RUBRIC_EXTENDED = {
    "E01": {"required": ["11.30", "14.30"]},
    "E02": {"required": ["45"]},
    "E03": {"required": ["vejetaryen"], "required_any": [["her gün", "evet"]]},
    "E04": {"required": ["nakit"], "required_any": [["kabul edilmez", "hayır"]]},
    "E05": {"required": ["20"]},
    "E06": {"required": ["30 nisan", "23.59"]},
    "E07": {"required": ["üniversite"]},
    "E08": {"required": ["10.00", "16.00"]},
    "E09": {"required": ["300"]},
    "E10": {"required": ["30"]},
    "E11": {"required": ["pazar"], "required_any": [["kapalı", "hayır"]]},
    "E12": {"required_any": [["üç", "3"]]},

    "E13": {"required": ["12.00", "15.00"], "gap": True},
    "E14": {"required": ["45"], "gap": True},
    "E15": {"required": ["çarşamba"], "gap": True},
    "E16": {"required": ["fıstık"], "gap": True},
    "E17": {"required": ["60"], "gap": True},
    "E18": {"required": ["kabul mektubu"], "gap": True},
    "E19": {"required": ["uzaktan"], "gap": True},
    "E20": {"required": ["09.00", "18.00"], "gap": True},
    "E21": {"required": ["07.00", "09.00"], "gap": True},
    "E22": {"required": ["16.00", "20.00"], "gap": True},
    "E23": {"required": ["22.00"], "gap": True},
    "E24": {"required": ["250.000"], "gap": True},

    "E25": {"none": True},
    "E26": {"none": True},
    "E27": {"none": True},
    "E28": {"none": True},
    "E29": {"none": True},
    "E30": {"none": True},
    "E31": {"none": True},
    "E32": {"none": True},
    "E33": {"none": True},
    "E34": {"none": True},
    "E35": {"none": True},
    "E36": {"none": True},
}
