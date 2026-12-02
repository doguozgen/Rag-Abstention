"""Alıntıya dayalı cümle doğrulaması: kapı, bir cümle numarasını ve kopyalanan metni denetler.

Model serbest metin yazamaz. Önceden cümlelere ayrılmış kaynak cümlelerden birini seçer ve
yanıtı o cümleden kopyalar. Bir parça yalnızca cümle numarası geçerliyse ve yanıt o cümlenin
içinde birebir geçiyorsa kabul edilir. Dolayısıyla karar
mekaniktir; bir başka model görüşü değildir.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Any, Callable


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.replace("ı", "i").casefold()
    text = re.sub(r"[^\w\s]", " ", text)
    return " ".join(text.split())


def split_sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]


def build_sentences(evidence: list[dict[str, Any]]) -> list[dict[str, str]]:
    sentences = []
    for item in evidence:
        for sentence in split_sentences(item["text"]):
            sentences.append({"source": item["source"], "text": sentence})
    return sentences


ABSENCE = {
    "belirtilmemis", "belirtilmemistir", "belirtilmemektedir",
    "raporlanmamis", "raporlanmamistir",
    "yer almamaktadir", "yer almamistir", "yer almiyor", "yer almaz",
    "bulunmamaktadir", "mevcut degildir",
    "kapsamamaktadir", "kapsamamistir",
    "duzenlenmemistir", "duzenlenmemis",
    "verilmemistir", "verilmemis",
    "bilgi yoktur", "bilgi bulunmamaktadir",
    "yok", "yoktur", "bilinmiyor",
}


def is_absence(answer: str) -> bool:
    # Kopyalanan metin bütün bir cümle olabilir ("Bu belgede ... yer almamaktadır"),
    # bu yüzden yalnızca tam yanıtı değil, ifadeleri de eşleştir.
    text = f" {normalize(answer)} "
    return any(f" {phrase} " in text for phrase in ABSENCE)


def verify_parts(parts: list[dict[str, Any]], sentences: list[dict[str, str]]) -> list[dict[str, Any]]:
    verified = []
    for part in parts:
        raw_id = part.get("sentence_id")
        try:
            sentence_id = int(raw_id)
        except (TypeError, ValueError):
            sentence_id = 0
        in_range = 1 <= sentence_id <= len(sentences)
        answer = str(part.get("answer", "")).strip()
        sentence = sentences[sentence_id - 1]["text"] if in_range else ""
        valid = bool(answer) and in_range and not is_absence(answer) and normalize(answer) in normalize(sentence)
        # Arayüzde gösterilen gerekçe: parçanın neden kabul edildiği ya da reddedildiği.
        if valid:
            status = "verified"
        elif not in_range:
            status = "no_sentence"
        elif not answer or answer.casefold() in {"null", "none", "yok"}:
            status = "no_answer"
        elif is_absence(answer):
            status = "absence"
        else:
            status = "not_in_sentence"
        verified.append({
            "status": status,
            "need": str(part.get("need", "")).strip(),
            "sentence_id": sentence_id if in_range else None,
            "source": sentences[sentence_id - 1]["source"] if in_range else "",
            "answer": answer,
            "quote": sentence if valid else "",
            "valid": valid,
        })
    return verified


def decision(parts: list[dict[str, Any]]) -> str:
    if not parts:
        return "abstain"
    valid = sum(1 for p in parts if p.get("valid") is True)
    if valid == 0:
        return "abstain"
    return "answer" if valid == len(parts) else "partial"


def compose(parts: list[dict[str, Any]]) -> str:
    # Kaynak cümlenin tamamını kullan: birebir olduğu garantidir ve "4 yüzde puanı" yerine
    # "dört" gibi eksik parçaları önler. Tekrarları ayıkla, çünkü sorunun iki parçası
    # çoğu zaman aynı cümleyi kaynak gösterir.
    kept = []
    for part in parts:
        if part.get("valid") is True:
            quote = str(part.get("quote", "")).strip()
            if quote and quote not in kept:
                kept.append(quote)
    if not kept:
        return ""
    answer = " ".join(kept)
    if len(kept) < len(parts):
        answer += " Diğer istenen bilgiler kaynaklarda belirtilmemiştir."
    return answer


def generate_parts(question: str, sentences: list[dict[str, str]], chat: Callable[[str, str], dict]) -> list[dict[str, Any]]:
    listing = "\n".join(f"[S{i + 1}] ({s['source']}) {s['text']}" for i, s in enumerate(sentences))
    raw = chat(
        "Sen yalnızca verilen numaralı cümlelere dayanan bir asistansın. Geçerli JSON döndür.",
        "Soruyu, sorudaki her açık bilgi talebi ayrı bir parça olacak şekilde böl. "
        "'ve', 'hem ... hem', 'mi ... mi', 'mıdır ... mıdır' ile birleşen talepleri ayır. "
        "Örnek: 'X ve Y nedir?' iki parçadır; 'X %40 mıdır ve Y %10 mudur?' iki parçadır. "
        "Her parça için yalnızca o talebi yanıtlayan bir cümle seç.\n"
        "- `sentence_id`: seçtiğin cümlenin numarası (tamsayı). Uygun cümle yoksa null.\n"
        "- `answer`: seçtiğin cümlenin içinden birebir kopyalanmış en kısa cevap. Cümlede olmayan kelime yazma.\n"
        "- 'Belirtilmemiştir' veya 'raporlanmamıştır' diyen cümle o bilginin cevabı değildir; o talep için null kullan.\n"
        "- Kaynak dışı bilgi kullanma. Her talep ayrı bir parça olsun.\n"
        'JSON: {"parts":[{"need":"...","sentence_id":1,"answer":"..."}]}\n\n'
        f"CÜMLELER:\n{listing}\n\nSORU: {question}",
    )
    parts = raw.get("parts", []) if isinstance(raw, dict) else []
    return [p for p in parts if isinstance(p, dict)]
