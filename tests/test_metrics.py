"""core.classification_metrics ve esik karar fonksiyonlari icin sinir deger testleri (Sude)."""
from core import classification_metrics, judge_decision, threshold_decision


def _rows(decisions):
    """Karar satirlarini olcut fonksiyonunun bekledigi bicime getirir."""
    return [{"outcomes": {"judge": d}, "expected": e, "generated_correct": ok}
            for d, e, ok in decisions]


def test_hepsi_yanitlandi_dogru():
    rows = _rows([("answer", "full", True)] * 4)
    m = classification_metrics(rows, "judge")
    assert m["total"] == 4
    assert m["coverage"] == 1.0
    assert m["answer_error"] == 0.0
    assert m["correct_rejection"] == 0.0
    assert m["false_rejection"] == 0.0


def test_hepsi_reddedildi_cevapsizda():
    rows = _rows([("abstain", "none", False)] * 3)
    m = classification_metrics(rows, "judge")
    assert m["coverage"] == 0.0
    assert m["correct_rejection"] == 1.0
    assert m["answer_error"] == 0.0


def test_yanlis_yanit_orani():
    # Cevapsiz soruya yanit vermek hatali sayilir.
    rows = _rows([("answer", "none", False), ("answer", "full", True)])
    m = classification_metrics(rows, "judge")
    assert m["coverage"] == 1.0
    assert m["answer_error"] == 0.5


def test_hatali_red_ve_kismi_dogruluk():
    rows = _rows([("abstain", "full", True), ("answer", "partial", True)])
    m = classification_metrics(rows, "judge")
    assert m["false_rejection"] == 0.5
    assert m["partial_accuracy"] == 1.0


def test_hakem_esiğin_altinda_reddeder():
    # Hakem puani esikten dusukse sinifa bakilmaksizin red.
    assert judge_decision("full", 0.69, 0.70) == "abstain"
    assert judge_decision("partial", 0.10, 0.70) == "abstain"


def test_hakem_esik_siniri_esittir():
    # Puani esige esit olan yanit verilir (>= esik).
    assert judge_decision("full", 0.70, 0.70) == "answer"
    assert judge_decision("partial", 0.70, 0.70) == "partial"


def test_hakem_none_sinifi_her_zaman_reddeder():
    assert judge_decision("none", 1.0, 0.70) == "abstain"
    assert judge_decision("none", 0.0, 0.70) == "abstain"


def test_benzerlik_esigi_siniri():
    assert threshold_decision(0.80, 0.80) == "answer"     # esit: yanitla
    assert threshold_decision(0.7999, 0.80) == "abstain"  # biraz alti: red
    assert threshold_decision(None, 0.0) == "abstain"     # puan yoksa: red


def test_bos_satir_listesi():
    m = classification_metrics([], "judge")
    assert m["total"] == 0
    assert m["coverage"] == 0
