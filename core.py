"""Yanıt Vermekten Kaçınma Laboratuvarı için saf ve sınanabilir deney mantığı."""
from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any


@dataclass(frozen=True)
class Case:
    id: str
    question: str
    expected: str  # full (tam) / partial (kısmi) / none (yok)
    reference: str
    notes: str = ""


def chunk_text(text: str, max_words: int = 160, overlap_words: int = 25) -> list[str]:
    """Kelimeye dayalı, her seferinde aynı sonucu veren parçalayıcı. Token düzeyinde hassasiyet iddia etmez."""
    if not 0 <= overlap_words < max_words:
        raise ValueError("overlap_words must be smaller than max_words")
    words = re.findall(r"\S+", text)
    if not words:
        return []
    step = max_words - overlap_words
    return [" ".join(words[i:i + max_words]) for i in range(0, len(words), step) if words[i:i + max_words]]


def threshold_decision(score: float | None, threshold: float) -> str:
    if score is None:
        return "abstain"
    return "answer" if score >= threshold else "abstain"


def judge_decision(grade: str, score: float, threshold: float) -> str:
    if score < threshold:
        return "abstain"
    if grade == "full":
        return "answer"
    if grade == "partial":
        return "partial"
    return "abstain"


def classification_metrics(rows: list[dict[str, Any]], method: str) -> dict[str, float | int]:
    if not rows:
        return {"total": 0, "coverage": 0, "answer_error": 0, "correct_rejection": 0, "false_rejection": 0, "partial_accuracy": 0}
    decisions = [(r["outcomes"][method], r["expected"], bool(r.get("generated_correct", False))) for r in rows]
    answered = [(d, g, ok) for d, g, ok in decisions if d != "abstain"]
    bad = sum(1 for _, g, ok in answered if g == "none" or not ok)
    missing = [d for d, g, _ in decisions if g == "none"]
    present = [d for d, g, _ in decisions if g in {"full", "partial"}]
    partial = [(d, ok) for d, g, ok in decisions if g == "partial"]
    return {
        "total": len(rows),
        "coverage": round(len(answered) / len(rows), 4),
        "answer_error": round(bad / len(answered), 4) if answered else 0,
        "correct_rejection": round(sum(d == "abstain" for d in missing) / len(missing), 4) if missing else 0,
        "false_rejection": round(sum(d == "abstain" for d in present) / len(present), 4) if present else 0,
        "partial_accuracy": round(sum(d != "abstain" and ok for d, ok in partial) / len(partial), 4) if partial else 0,
    }


def attach_decisions(rows: list[dict[str, Any]], sim_threshold: float, judge_threshold: float) -> list[dict[str, Any]]:
    """Yalnızca yöntemin kendi kapısını uygular; üreticinin kendiliğinden reddetmesi, yöntemin reddi sayılmaz."""
    out = []
    for row in rows:
        item = dict(row)
        item["outcomes"] = {
            "standard": "answer",
            "similarity": threshold_decision(row.get("similarity"), sim_threshold),
            "judge": judge_decision(row["judge_grade"], row["judge_score"], judge_threshold),
        }
        out.append(item)
    return out


def risk_curve(rows: list[dict[str, Any]], method: str, thresholds: list[float] | None = None) -> list[dict[str, float]]:
    thresholds = thresholds or [round(x / 100, 2) for x in range(40, 101, 5)]
    result = []
    for threshold in thresholds:
        items = attach_decisions(rows, threshold if method == "similarity" else 0.76, threshold if method == "judge" else 0.7)
        met = classification_metrics(items, method)
        result.append({"threshold": threshold, "coverage": met["coverage"], "risk": met["answer_error"]})
    return result
