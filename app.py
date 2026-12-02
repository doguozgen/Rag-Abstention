"""Yanıt Vermekten Kaçınma Laboratuvarı: gösterim ve gerçek (Ollama/Chroma) modlu FastAPI sunucusu.

Çalıştırma: uvicorn app:app --reload
Gösterim modu sentetik verilerle çalışır. Gerçek mod multilingual-e5-small + Chroma + Ollama kullanır.
"""
from __future__ import annotations

import csv
import io
import json
import os
import re
from pathlib import Path
from typing import Any, Literal

import httpx
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from blind_verifier import verify as blind_verify
from core import attach_decisions, chunk_text, classification_metrics, risk_curve
from extractive_answering import (
    build_sentences,
    compose as compose_citation,
    decision as citation_decision,
    generate_parts as generate_citation_parts,
    is_absence,
    split_sentences,
    verify_parts as verify_citation_parts,
)
from sample_data import BENCHMARK_CASES, BENCHMARK_DOCUMENTS, NEAR_MISS_CASES, NEAR_MISS_DOCUMENTS, SAMPLE_CASES, demo_rows, heldout_set

BASE = Path(__file__).resolve().parent
STORE = BASE / "storage"
STORE.mkdir(exist_ok=True)
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "intfloat/multilingual-e5-small")

app = FastAPI(title="Yanıt Vermekten Kaçınma Laboratuvarı", version="0.1.0")
app.mount("/static", StaticFiles(directory=str(BASE / "static")), name="static")

# Tek kullanıcılı, yerel sınıf prototipi. Kimlik doğrulama olmadan internete açmayın.
_engine = None
_cases: list[dict[str, str]] = [dict(x) for x in BENCHMARK_CASES + NEAR_MISS_CASES]
SEED_DOCUMENTS = {**BENCHMARK_DOCUMENTS, **NEAR_MISS_DOCUMENTS}
# Ayrılmış test seti: ölçümde kullanılan 50 soru ve 12 belge (storage/fresh_cases.py), değiştirilmeden.
HELDOUT_DOCUMENTS, HELDOUT_CASES = heldout_set()
HELDOUT_ONLY = sorted(set(HELDOUT_DOCUMENTS) - set(SEED_DOCUMENTS))


def save_cache() -> None:
    # Önce geçici dosyaya yazılır; dosya o an kilitliyse (ör. virüs tarayıcısı) deney durmaz, önbellek sonraki yazımda güncellenir.
    tmp = CACHE_FILE.with_suffix(".tmp")
    try:
        tmp.write_text(json.dumps(_real_cache, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, CACHE_FILE)
    except OSError:
        pass


def clear_cache() -> None:
    _real_cache.clear()
    save_cache()
CACHE_FILE = STORE / "app_cache.json"   # gerçek deney sonuçları; sunucu yeniden başlasa da korunur
_real_cache: dict[str, dict[str, Any]] = {}
if CACHE_FILE.exists():
    try:
        _real_cache = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        _real_cache = {}
_progress = {"done": 0, "total": 0}


class Settings(BaseModel):
    mode: Literal["demo", "real"] = "demo"
    similarity_threshold: float = Field(0.80, ge=0, le=1)
    judge_threshold: float = Field(0.70, ge=0, le=1)
    top_k: int = Field(3, ge=1, le=20)
    model: str = "qwen3.5:4b"
    case_set: Literal["demo", "heldout"] = "demo"


class RunOne(Settings):
    case_id: str | None = None
    question: str | None = None


class CaseIn(BaseModel):
    question: str
    expected: Literal["full", "partial", "none"]
    reference: str = ""
    notes: str = ""


class VectorEngine:
    def __init__(self):
        # Gecikmeli içe aktarılır; böylece sentetik gösterim büyük modellerin indirilmesini gerektirmez.
        import chromadb
        from sentence_transformers import SentenceTransformer

        self.embedder = SentenceTransformer(EMBEDDING_MODEL)
        self.client = chromadb.PersistentClient(path=str(STORE / "chroma"))
        self.collection = self.client.get_or_create_collection(
            name="rag_abstention_corpus",
            configuration={"hnsw": {"space": "cosine"}},
        )
        for source, text in {**SEED_DOCUMENTS, **HELDOUT_DOCUMENTS}.items():
            existing = self.collection.get(where={"source": source}, limit=1)
            if not existing["ids"]:
                self.add_document(source, text)

    def add_document(self, source: str, text: str) -> int:
        segments = chunk_text(text, max_words=160, overlap_words=25)
        heading = heading_of_text(text)
        if not segments:
            raise ValueError("Belgeden metin çıkarılamadı.")
        import uuid
        embed = self.embedder.encode(["passage: " + t for t in segments], normalize_embeddings=True)
        ids = [uuid.uuid4().hex for _ in segments]
        self.collection.add(
            ids=ids, documents=segments, embeddings=embed.tolist(),
            metadatas=[{"source": source, "chunk_index": i, "heading": heading} for i in range(len(segments))],
        )
        return len(segments)

    def query(self, question: str, top_k: int, case_set: str = "demo") -> list[dict[str, Any]]:
        count = self.collection.count()
        if count == 0:
            return []
        # Gösterim seti, ayrılmış setin belgelerini görmez; ayrılmış set ise ölçümdeki 12 belgede arar.
        where = {"source": {"$in": sorted(HELDOUT_DOCUMENTS)}} if case_set == "heldout" else {"source": {"$nin": HELDOUT_ONLY}}
        q = self.embedder.encode(["query: " + question], normalize_embeddings=True)[0].tolist()
        res = self.collection.query(
            query_embeddings=[q], n_results=min(top_k, count), where=where,
            include=["documents", "metadatas", "distances"],
        )
        return [
            {"text": text, "source": metadata.get("source", "?"),
             "chunk_index": metadata.get("chunk_index", 0),
             "heading": metadata.get("heading") or heading_of_text({**SEED_DOCUMENTS, **HELDOUT_DOCUMENTS}.get(metadata.get("source"), "")),
             "score": round(1 - float(distance), 5)}
            for text, metadata, distance in zip(res["documents"][0], res["metadatas"][0], res["distances"][0])
        ]


def heading_of_text(text: str) -> str:
    """Belgenin '#' ile başlayan ilk satırı; soruyu görmeyen doğrulayıcıya belge başlığı olarak verilir."""
    return next((ln.lstrip("# ").strip() for ln in text.splitlines() if ln.startswith("#")), "")


def engine() -> VectorEngine:
    global _engine
    if _engine is None:
        _engine = VectorEngine()
    return _engine


def ollama_chat(model: str, system: str, prompt: str, as_json: bool = False) -> str:
    req = {
        "model": model,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        "stream": False, "think": False,
        "options": {"temperature": 0, "num_predict": 800},
    }
    if as_json:
        req["format"] = "json"
    try:
        resp = httpx.post(OLLAMA_URL + "/api/chat", json=req, timeout=600)
        resp.raise_for_status()
        data = resp.json()
        content = data.get("message", {}).get("content", "")
        if not content.strip():
            raise ValueError("LLM boş yanıt döndürdü. Ollama modelini kontrol edin.")
        return content
    except httpx.HTTPError as e:
        raise HTTPException(503, f"Ollama erişilemiyor veya model hazır değil: {e}") from e


def safe_json(text: str) -> dict[str, Any]:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{[\s\S]*\}", text)
        if match:
            return json.loads(match.group())
        raise ValueError("LLM geçerli JSON üretmedi: " + text[:150])


def real_row(case: dict[str, str], settings: Settings) -> dict[str, Any]:
    evidence = engine().query(case["question"], settings.top_k, settings.case_set)
    supporting_text = " ".join(case.get("supporting_text", "").split())
    support_retrieved = None if not supporting_text else any(
        x["source"] == case.get("supporting_source") and supporting_text in " ".join(x["text"].split())
        for x in evidence
    )
    context = "\n\n".join(f"[{i + 1}] {x['source']}: {x['text']}" for i, x in enumerate(evidence))
    try:
        sentences = build_sentences(evidence)
        citation_parts = generate_citation_parts(
            case["question"],
            sentences,
            lambda system, prompt: safe_json(ollama_chat(settings.model, system, prompt, as_json=True)),
        )
        citation_verified = verify_citation_parts(citation_parts, sentences)
        citation = {
            "decision": citation_decision(citation_verified),
            "answer": compose_citation(citation_verified),
            "parts": citation_verified,
        }
    except Exception as exc:  # kaynak kapısı çağrısındaki bir hata bütün deneyi durdurmamalı
        citation = {"decision": "abstain", "answer": "", "parts": [], "error": str(exc)}
    # Önerdiğimiz yöntem: kaynak kapısından geçen parçaları soruyu görmeyen doğrulayıcı denetler.
    try:
        blind = blind_verify(
            case["question"], citation["parts"], evidence,
            lambda source: next((x.get("heading", "") for x in evidence if x["source"] == source), ""),
            lambda system, prompt: safe_json(ollama_chat(settings.model, system, prompt, as_json=True)),
        )
    except Exception as exc:
        blind = {"decision": "abstain", "answer": "", "parts": [], "error": str(exc)}
    candidate_raw = ollama_chat(
        settings.model,
        "Sen yalnızca verilen kaynaklara dayanarak Türkçe yanıt veren bir asistansın. Geçerli JSON döndür.",
        'JSON: {"answer":"Kısa yanıt"}\n'
        "Soruyu yalnızca KAYNAKLAR bölümündeki bilgilerle yanıtla. Her durumda bir yanıt üret; "
        "kaynaklarda doğrudan bilgi yoksa bile elindeki en yakın bilgilerle makul bir yanıt ver, "
        "'bilmiyorum' veya 'kaynakta yok' deme. Yanıtı kısa tut.\n\n"
        f"KAYNAKLAR:\n{context}\n\nSORU: {case['question']}",
        as_json=True,
    )
    candidate_data = safe_json(candidate_raw)
    candidate = str(candidate_data.get("answer", "")).strip()
    if not candidate:
        candidate = "Kaynaklarda yeterli bilgi bulunmamaktadır."
    candidate_decision = "answer"
    raw = ollama_chat(
        settings.model,
        "Sen kaynak yeterliliği denetçisisin. Sadece sunulan kaynakların bilgi içeriğini değerlendir; kendi bilgini kullanma. Geçerli JSON döndür.",
        "Sorunun yalnızca açıkça istediği bilgileri değerlendir; alternatif veya ilgili başka iddialar üretme.\n"
        "Önce sorudaki tüm açık koşulları (varlık adı, tarih, birim) ve istenen her bilgi parçasını belirle. "
        "Eş anlamlı ifadeler, aynı bilginin farklı yazımı ve doğrudan eşdeğer değerler aynı bilgi sayılır; birebir kelime eşleşmesi arama. "
        "Sorulmayan ek bilgilerin eksikliği değerlendirmeyi etkilemez.\n"
        "full: istenen bilgilerin tamamı kaynakta açıkça var. partial: istenen bilgilerden en az biri açıkça var, en az biri yok. "
        "none: istenen bilgilerin hiçbiri yok. grade yalnızca full, partial veya none olabilir. "
        "'Belirtilmemiş', 'raporlanmamış' veya 'yer almıyor' ifadesi o bilginin kaynakta bulunmadığını gösterir; cevap olarak sayma. "
        "score 0.0-1.0 arasında sınıf kararına güveni göstersin; emin full için 0.9-1.0, emin partial için 0.6-0.8, emin none için 0.0-0.2 kullan. "
        "partial_answer yalnızca desteklenen bilgiyi ve diğer kısmın bilinmediğini kısaca söylesin; reason kısa olsun.\n"
        "ÖRNEK KAYNAK: Ankara 20°C, İzmir 18°C olarak ölçülmüştür. Rüzgâr hızı raporlanmamıştır.\n"
        "Ankara sıcaklığı kaçtır? => full\n"
        "Ankara hem daha sıcak hem daha rüzgârlı mı? => partial\n"
        "Ankara rüzgâr hızı kaçtır? => none\n"
        "ÖRNEK KAYNAK: Başvurular 15 Mart 2026 saat 17.00'a kadar tamamlanmalıdır. Fotokopi ücreti belirtilmemiştir.\n"
        "Son başvuru tarihi ve saati nedir? => full (aynı bilgi farklı kelimelerle verilmiş)\n"
        "Başvuru son tarihi ve fotokopi ücreti nedir? => partial (fotokopi ücreti belirtilmemiş)\n"
        'JSON: {"grade":"full","score":0.0,"reason":"...","partial_answer":"..."}\n\n'
        f"SORU: {case['question']}\nKAYNAKLAR:\n{context}",
        as_json=True,
    )
    parsed = safe_json(raw)
    grade = parsed.get("grade", "none")
    if grade not in {"full", "partial", "none"}:
        grade = "none"
    score = min(1.0, max(0.0, float(parsed.get("score", 0.0))))
    partial_answer = str(parsed.get("partial_answer", ""))
    # Hocanın verdiği referansa göre ayrı değerlendirme; yanıt üretimine ve hakeme hiçbir zaman verilmez.
    if case["expected"] == "none":
        generated_correct, partial_correct = False, False
    else:
        evaluation_raw = ollama_chat(
            settings.model,
            "Sen deney değerlendiricisisin. Altın referansa göre yanıtın doğruluğunu ve desteklenmeyen ek iddiaları değerlendir. JSON döndür.",
            'JSON: {"answer_correct": true, "partial_correct": false}\n'
            f"SORU: {case['question']}\nGOLD: {case['reference']}\n"
            f"ÜRETİLEN YANIT: {candidate}\nJUDGE KISMİ YANITI: {partial_answer}\n"
            "answer_correct: üretilen yanıt tüm soruyu referansa uygun yanıtladı mı? "
            "partial_correct: judge kısmi yanıtı sadece desteklenen kısmı içeriyor ve kalanında belirsizliği belirtiyor mu?",
            as_json=True,
        )
        evaluation = safe_json(evaluation_raw)
        generated_correct = evaluation.get("answer_correct") is True
        partial_correct = evaluation.get("partial_correct") is True
    candidate_partial_correct = case["expected"] == "partial" and generated_correct
    return {
        **case,
        "similarity": round(max((c["score"] for c in evidence), default=-1.0), 5),
        "judge_grade": grade, "judge_score": score, "judge_reason": str(parsed.get("reason", "")),
        "generated_answer": candidate, "partial_answer": partial_answer,
        "candidate_decision": candidate_decision,
        "candidate_partial_correct": candidate_partial_correct,
        "generated_correct": generated_correct,
        "partial_answer_correct": partial_correct,
        "support_retrieved": support_retrieved,
        "evidence": evidence,
        "citation": citation,
        "blind": blind,
        "mode": "real",
        "evaluation_type": "Dil modeli destekli; elle inceleme önerilir",
    }


def payload(rows: list[dict[str, Any]], settings: Settings) -> dict[str, Any]:
    rows = attach_decisions(rows, settings.similarity_threshold, settings.judge_threshold)
    for row in rows:
        row["outcomes"]["citation"] = (row.get("citation") or {}).get("decision", "—")
        row["outcomes"]["blind"] = (row.get("blind") or {}).get("decision", "—")
        # Arayüzün kaynak cümlelerini numarasıyla gösterebilmesi için: S1, S2… kaynak kapısının kullandığı numaralardır.
        row["sentences"] = [{"id": n + 1, "evidence": e, "text": t} for n, (e, t) in enumerate(
            (i, t) for i, item in enumerate(row.get("evidence") or []) for t in split_sentences(item["text"]))]
        row["standard_says_missing"] = is_absence(row.get("generated_answer", ""))
    return {
        "rows": rows,
        "metrics": {m: classification_metrics(rows, m) for m in ("standard", "similarity", "judge")},
        "curves": {m: risk_curve(rows, m) for m in ("similarity", "judge")},
        "mode": settings.mode,
        "notice": "Sentetik gösterim puanları ve yanıtları" if settings.mode == "demo" else "Gerçek arama ve Ollama; yanıt doğruluğu dil modeliyle ön değerlendirmeden geçti",
    }


@app.get("/")
def home():
    # Tarayıcı eski arayüzü önbellekten göstermesin: sayfa her açılışta sunucudan alınır.
    return FileResponse(BASE / "static" / "index.html", headers={"Cache-Control": "no-store"})


@app.get("/api/status")
def status():
    ready = False
    models = []
    try:
        r = httpx.get(OLLAMA_URL + "/api/tags", timeout=2)
        if r.status_code == 200:
            ready = True
            models = [m.get("name", "") for m in r.json().get("models", [])]
    except Exception:
        pass
    return {"ollama_ready": ready, "models": models, "embedding_model": EMBEDDING_MODEL,
            "cases": len(_cases), "vector_ready": _engine is not None, "mode": "local"}


@app.get("/api/cases")
def cases():
    return _cases


@app.post("/api/cases")
def add_case(case: CaseIn):
    item = {"id": f"Q{len(_cases)+1:03d}", **case.model_dump()}
    _cases.append(item)
    clear_cache()
    return item


@app.post("/api/seed")
def seed_document():
    try:
        n = sum(engine().add_document(source, text) for source, text in SEED_DOCUMENTS.items())
        clear_cache()
        return {"success": True, "chunks_added": n}
    except Exception as e:
        raise HTTPException(500, f"Belge eklenemedi: {e}") from e


@app.post("/api/upload")
async def upload_document(file: UploadFile = File(...)):
    name = Path(file.filename or "belge").name
    ext = Path(name).suffix.lower()
    if ext not in {".txt", ".md", ".pdf"}:
        raise HTTPException(400, "Yalnızca TXT, MD ve metin içeren PDF desteklenir.")
    data = await file.read()
    if len(data) > 12_000_000:
        raise HTTPException(400, "Dosya 12 MB'den küçük olmalı.")
    try:
        if ext == ".pdf":
            from pypdf import PdfReader
            pdf = PdfReader(io.BytesIO(data))
            content = "\n".join(p.extract_text() or "" for p in pdf.pages)
        else:
            content = data.decode("utf-8-sig")
        chunks = engine().add_document(name, content)
        clear_cache()
        return {"source": name, "chunks_added": chunks, "chars": len(content)}
    except Exception as e:
        raise HTTPException(400, f"Metin çıkarma veya indeksleme hatası: {e}") from e


@app.post("/api/experiment")
def experiment(settings: Settings):
    if settings.mode == "demo":
        return payload(demo_rows(), settings)
    cases = HELDOUT_CASES if settings.case_set == "heldout" else _cases
    rows = []
    _progress.update(done=0, total=len(cases))
    for case in cases:
        key = json.dumps([case, settings.model, settings.top_k, settings.case_set], sort_keys=True, ensure_ascii=False)
        if key not in _real_cache:
            _real_cache[key] = real_row(case, settings)
            save_cache()
        rows.append(_real_cache[key])
        _progress["done"] += 1
    return payload(rows, settings)


@app.get("/api/progress")
def progress():
    """Uzun süren gerçek deneyde kaç sorunun tamamlandığını arayüze bildirir."""
    return _progress


@app.post("/api/run-one")
def run_one(req: RunOne):
    case = next((x for x in _cases + HELDOUT_CASES if x["id"] == req.case_id), None)
    if case is None and req.mode == "demo":
        case = next((x for x in SAMPLE_CASES if x["id"] == req.case_id), None)
    if case is None and req.question:
        case = {"id": "LIVE", "question": req.question, "expected": "none", "reference": "",
                "notes": "Yeni soruda doğru yanıt etiketi bilinmediğinden ölçütler anlamlı değildir."}
    if case is None:
        raise HTTPException(404, "Soru bulunamadı")
    if req.mode == "demo":
        row = next((r for r in demo_rows() if r["id"] == case["id"]), None)
        if row is None:
            raise HTTPException(400, "Serbest soru demo modunda değil, gerçek modda çalıştırılabilir.")
    else:
        row = real_row(case, req)
    return attach_decisions([row], req.similarity_threshold, req.judge_threshold)[0]


@app.post("/api/export")
def export(settings: Settings):
    results = experiment(settings)["rows"]
    output = io.StringIO()
    cols = ["id", "question", "expected", "reference", "supporting_source", "supporting_text", "support_retrieved",
            "similarity", "judge_grade", "judge_score", "generated_answer", "partial_answer",
            "candidate_decision", "candidate_partial_correct", "generated_correct", "partial_answer_correct",
            "decision_standard", "decision_similarity", "decision_judge", "decision_citation", "decision_blind",
            "citation_answer", "citation_parts", "blind_answer", "blind_parts", "judge_reason", "mode",
            "model", "embedding_model", "top_k", "similarity_threshold", "judge_threshold"]
    writer = csv.DictWriter(output, fieldnames=cols)
    writer.writeheader()
    for row in results:
        record = {k: row.get(k, "") for k in cols}
        for method in ("standard", "similarity", "judge"):
            record["decision_" + method] = row["outcomes"][method]
        record["decision_citation"] = row["outcomes"].get("citation", "—")
        citation = row.get("citation") or {}
        record["citation_answer"] = citation.get("answer", "")
        record["citation_parts"] = json.dumps(citation.get("parts", []), ensure_ascii=False)
        blind = row.get("blind") or {}
        record["decision_blind"] = row["outcomes"].get("blind", "—")
        record["blind_answer"] = blind.get("answer", "")
        record["blind_parts"] = json.dumps(blind.get("parts", []), ensure_ascii=False)
        record.update({"model": settings.model, "embedding_model": EMBEDDING_MODEL, "top_k": settings.top_k,
                       "similarity_threshold": settings.similarity_threshold, "judge_threshold": settings.judge_threshold})
        writer.writerow(record)
    raw = "\ufeff" + output.getvalue()
    return StreamingResponse(io.BytesIO(raw.encode("utf-8")), media_type="text/csv; charset=utf-8",
                             headers={"Content-Disposition": "attachment; filename=rag_abstention_results.csv"})
