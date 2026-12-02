"""core.chunk_text icin kenar durum testleri (Yasemin)."""
import pytest

from core import chunk_text


def test_bos_metin():
    assert chunk_text("") == []
    assert chunk_text("   \n  ") == []


def test_tek_kelime():
    assert chunk_text("merhaba") == ["merhaba"]
    assert chunk_text("merhaba", max_words=5, overlap_words=2) == ["merhaba"]


def test_tam_sigiyor():
    # 4 kelime, pencere 4, ortusme 0: tek parca, girdiyle birebir ayni.
    words = "w1 w2 w3 w4"
    assert chunk_text(words, max_words=4, overlap_words=0) == [words]


def test_ortusme_pencereleri():
    chunks = chunk_text("a b c d e f g", max_words=4, overlap_words=2)
    assert chunks[0] == "a b c d"
    assert chunks[1] == "c d e f"   # ardistik iki parca 2 kelime ortak tasiyor
    assert chunks[2] == "e f g"


def test_ortusmesiz_bolme():
    chunks = chunk_text("a b c d e f g h", max_words=4, overlap_words=0)
    assert chunks == ["a b c d", "e f g h"]


def test_kelime_basi_parcalar():
    assert chunk_text("a b c", max_words=1, overlap_words=0) == ["a", "b", "c"]


@pytest.mark.parametrize("max_words,overlap_words", [(4, 4), (4, 5), (0, 0), (1, 1), (10, -1)])
def test_gecersiz_ortusme_hata_verir(max_words, overlap_words):
    with pytest.raises(ValueError):
        chunk_text("a b c d", max_words=max_words, overlap_words=overlap_words)
