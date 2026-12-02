"""Önerdiğimiz yöntem: soruyu görmeyen doğrulayıcı.

storage/exp_blind.py içindeki dondurulmuş kolun ("blind inverse gate") uygulamaya taşınmış hâlidir.
Kurallar ve sabitler aynıdır; yalnızca her adımın gerekçesi de döndürülür ki arayüz kararı açıklayabilsin.

Kaynak kapısından geçen her parça için üç denetim yapılır:
  1. Sadakat: modelin ele aldığı talep ("need"), kullanıcının sorusuyla en az %30 kelime kökü paylaşmalıdır.
  2. Doğrudan karşılaştırma: talebin her içerik kelimesi kaynak cümlede, belge başlığında ya da dosya adında
     geçiyorsa parça model çağrısı yapılmadan kabul edilir.
  3. Ters sorular: geçmiyorsa ayrı bir model çağrısı YALNIZCA başlığı, kaynak cümleyi ve yanıtı görür ve
     "bu cümle bu yanıtla hangi soruları cevaplar?" diye dört soru yazar. Kullanıcının sorusu bu çağrıya
     hiç verilmez. Talepte hâlâ karşılığı bulunmayan kelime kalırsa parça reddedilir ve o kelime gösterilir.
Son karar bir dil modeline değil, bu dosyadaki koda aittir.
"""
from __future__ import annotations

import re
from typing import Any, Callable

from extractive_answering import build_sentences, compose, decision, normalize

FIDELITY_MIN = 0.3
N_INVERSE = 4

# ------------------------------------------------------------------ 1. sadakat (exp_placebo.fidelity ile aynı)
FIDELITY_STOP = set("ve veya ile icin bir bu su o de da mi mu midir mudur mi midir nedir kac kadar hangi hem ne en var yok "
                    "olan olarak gibi her daha cok ise ya".split())


def stems(text: str) -> set[str]:
    return {t[:5] for t in normalize(text).split() if len(t) >= 3 and t not in FIDELITY_STOP}


def fidelity(need: str, question: str) -> float:
    need_s = stems(need)
    return len(need_s & stems(question)) / len(need_s) if need_s else 1.0


# ------------------------------------------------------------------ 2-3. kelime karşılaştırması (exp_blind ile aynı)
STOP = set("ve veya ile icin bir bu su de da mi mu midir mudur nedir ne kac kactir kadar kadardir hangi hem en var "
           "vardir yok olan olarak gibi her daha ise ya kim kimin nasil nerede nereden zaman gore "
           "tarafindan arasinda arasindadir ait ilgili gereken gerekir olmalidir olmali olabilir olur".split())
KEEP_SHORT = {"az", "cok", "ilk", "son", "gec", "tl", "ay", "gun", "yil", "gb", "km",
              "tek", "cift", "iki", "uc", "bes", "on", "sut", "su", "is", "ic", "dis", "ev"}
SUFFIX = {"", "dir", "tir", "dur", "tur", "i", "u", "a", "e", "in", "un", "da", "de", "lik", "lar", "ler",
          "yi", "si", "lari", "leri", "ta", "te", "nin", "nun", "ya", "ye"}
PRIVATIVE = ("siz", "suz")   # -sız/-siz/-suz/-süz: kablosuz ile kablolu ayrı kelimelerdir
SOFT = {"b": "p", "d": "t", "g": "k"}


def content_tokens(word: str, capitals: set[str]) -> list[str]:
    out = []
    for t in normalize(word).split():
        if (t in STOP and t not in KEEP_SHORT) or t.startswith("kac"):   # kaç, kaçta: soru kelimeleri
            continue
        if any(ch.isdigit() for ch in t) or len(t) >= 4 or t in KEEP_SHORT or (len(t) == 1 and t in capitals):
            out.append(t)
    return out


def _stem(t: str) -> str:
    return t[:3] + SOFT.get(t[3], t[3]) if len(t) >= 4 else t


def _privative(t: str) -> bool:
    return any(p in t[3:] for p in PRIVATIVE)


def covered(t: str, vocab: list[str]) -> bool:
    if any(ch.isdigit() for ch in t) or len(t) == 1:
        return t in vocab
    if len(t) <= 3:
        return any(s.startswith(t) and s[len(t):] in SUFFIX for s in vocab)
    # İlk dört harf karşılaştırılır; ünsüz yumuşaması (kitap/kitabı) aynı kök sayılır.
    return any(_stem(s) == _stem(t) and _privative(s) == _privative(t) for s in vocab)


def capitals_of(text: str) -> set[str]:
    return {normalize(m) for m in re.findall(r"(?<![\wçğıöşüÇĞİÖŞÜ])[A-ZÇĞİÖŞÜ](?![a-zçğıöşüA-ZÇĞİÖŞÜ])", text)}


def leftover_phrases(need: str, vocab: list[str]) -> list[str]:
    """Talepte, içerik kelimeleri söz dağarcığında bulunmayan ardışık kelime gruplarını döndürür."""
    caps = capitals_of(need)
    words = need.split()
    flags = []
    for w in words:
        toks = content_tokens(w, caps)
        flags.append(bool(toks) and not all(covered(t, vocab) for t in toks))
    phrases, i = [], 0
    while i < len(words):
        if flags[i]:
            j = i
            while j + 1 < len(words) and flags[j + 1]:
                j += 1
            start = i - 1 if i > 0 and normalize(words[i - 1]) == "en" else i
            phrases.append(" ".join(words[start:j + 1]).strip(" ?.,;:"))
            i = j + 1
        else:
            i += 1
    return phrases


def inverse_questions(heading: str, sentence: str, answer: str, chat: Callable[[str, str], dict]) -> list[str]:
    """Kanıt tarafı. İstemde kullanıcının sorusundan hiçbir iz yoktur."""
    parsed = chat(
        "Sen bir sınav sorusu yazarısın. Yalnızca verilen cümleye dayanırsın. Geçerli JSON döndür.",
        "Bir belgenin BAŞLIĞI, o belgeden bir CÜMLE ve cümleden seçilmiş bir CEVAP veriliyor.\n"
        f"Bu cümlenin yanıtladığı ve cevabı tam olarak CEVAP olan {N_INVERSE} soru yaz.\n"
        "- Her soru, cümlenin CEVAP hakkında söylediği her koşulu açıkça içersin: kim ya da ne için, hangi gün ya da dönem, "
        "en az mı en fazla mı, hangi birim.\n"
        "- Soruları birbirinden farklı kelimelerle kur: eş anlamlılar kullan ve cevabın NE olduğunu adlandır "
        "(ücret, fiyat, süre, saat, tarih, sayı, oran, yer gibi).\n"
        "- Cümlede söylenmeyen hiçbir bilgi, kişi, nesne ya da koşul ekleme.\n"
        'JSON: {"questions":["...","..."]}\n\n'
        f"BAŞLIK: {heading}\nCÜMLE: {sentence}\nCEVAP: {answer}")
    qs = parsed.get("questions", []) if isinstance(parsed, dict) else []
    return [str(q).strip() for q in qs if str(q).strip()][:N_INVERSE + 2] if isinstance(qs, list) else []


def verify(question: str, parts: list[dict[str, Any]], evidence: list[dict[str, Any]],
           heading_of: Callable[[str], str], chat: Callable[[str, str], dict]) -> dict[str, Any]:
    """Kaynak kapısının parçalarını sırayla denetler; her parça için kararın gerekçesini de döndürür."""
    sentences = build_sentences(evidence)
    checked = []
    for part in parts:
        item = {**part, "fidelity": None, "base_leftover": [], "inverse_questions": [], "leftover": [], "step": "gate"}
        ok = part.get("valid") is True
        if ok:
            item["fidelity"] = round(fidelity(part["need"], question), 3)
            if item["fidelity"] < FIDELITY_MIN:
                ok, item["step"] = False, "fidelity"
        if ok:
            cited = sentences[part["sentence_id"] - 1]
            heading = heading_of(cited["source"])
            base = normalize(f"{cited['text']} {heading} {cited['source'].rsplit('.', 1)[0]}").split()
            item["heading"] = heading
            item["base_leftover"] = leftover_phrases(part["need"], base)
            item["step"] = "direct"
            if item["base_leftover"]:
                item["step"] = "inverse"
                item["inverse_questions"] = inverse_questions(heading, cited["text"], part["answer"], chat)
                vocab = base + normalize(" ".join(item["inverse_questions"])).split()
                item["leftover"] = leftover_phrases(part["need"], vocab)
                ok = not item["leftover"]
        item["valid"] = ok
        item["quote"] = part.get("quote", "") if ok else ""
        checked.append(item)
    return {"decision": decision(checked), "answer": compose(checked), "parts": checked}
