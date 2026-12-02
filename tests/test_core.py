from core import chunk_text, attach_decisions, classification_metrics, threshold_decision, judge_decision, risk_curve
from extractive_answering import (
    build_sentences, compose as compose_extractive, decision as extractive_decision,
    is_absence, normalize, split_sentences, verify_parts,
)
from sample_data import demo_rows


def test_chunking_overlap():
    chunks = chunk_text('one two three four five six seven', max_words=4, overlap_words=2)
    assert chunks[:2] == ['one two three four', 'three four five six']


def test_threshold_boundary():
    assert threshold_decision(.8, .8) == 'answer'
    assert threshold_decision(.79, .8) == 'abstain'
    assert threshold_decision(None, 0) == 'abstain'


def test_judge_partial():
    assert judge_decision('partial', .8, .7) == 'partial'
    assert judge_decision('partial', .5, .7) == 'abstain'
    assert judge_decision('none', .95, .7) == 'abstain'


def test_demo_comparison():
    rows = attach_decisions(demo_rows(), .8, .7)
    assert len(rows) == 12
    assert rows[3]['outcomes']['similarity'] == 'answer'  # benzerlik yüksek ama desteklenmiyor
    assert rows[3]['outcomes']['judge'] == 'abstain'
    assert rows[5]['outcomes']['judge'] == 'partial'
    mm = classification_metrics(rows, 'judge')
    assert mm['coverage'] > 0
    assert 0 <= mm['answer_error'] <= 1
    assert len(risk_curve(demo_rows(), 'similarity')) > 2
    rows[5]['generated_correct'] = False
    assert classification_metrics(rows, 'judge')['partial_accuracy'] == 0


def test_real_pipeline_with_fake_model(monkeypatch):
    """Model ağırlıklarını indirmeden gerçek akışın düzenini sınayan hızlı test."""
    import app as mod

    class FakeEngine:
        def query(self, question, top_k, case_set="demo"):
            return [{"source": "test.txt", "text": "Model A'nın doğruluk oranı %91'dir.", "score": .88}]

    calls = iter([
        '{"parts":[{"need":"doğruluk","sentence_id":1,"answer":"%91"}]}',
        '{"answer":"Model A\'nın doğruluk oranı %91\'dir."}',
        '{"grade":"full","score":0.93,"reason":"Kaynakta mevcut","partial_answer":""}',
        '{"answer_correct":true,"partial_correct":false}',
    ])
    monkeypatch.setattr(mod, 'engine', lambda: FakeEngine())
    monkeypatch.setattr(mod, 'ollama_chat', lambda *args, **kwargs: next(calls))
    from app import Settings, real_row
    item = real_row({"id":"T1","question":"Model A'nın doğruluğu?","expected":"full","reference":"%91",
                     "supporting_source":"test.txt","supporting_text":"Model A'nın doğruluk oranı %91'dir."}, Settings(mode='real'))
    assert item['judge_grade'] == 'full'
    assert item['support_retrieved'] is True
    assert item['generated_correct'] is True
    assert item['similarity'] == .88
    assert item['candidate_decision'] == 'answer'
    assert item['citation']['decision'] == 'answer'

    calls = iter([
        '{"parts":[]}',
        '{"answer":""}',
        '{"grade":"none","score":0.05,"reason":"Kaynakta yok","partial_answer":""}',
    ])
    item = real_row({"id":"T2","question":"Bilinmeyen değer?","expected":"none","reference":""}, Settings(mode='real'))
    assert item['candidate_decision'] == 'answer'
    assert item['generated_answer'] == 'Kaynaklarda yeterli bilgi bulunmamaktadır.'

    calls = iter([
        '{"parts":[]}',
        '{"answer":"Model A daha doğru; enerji bilinmiyor"}',
        '{"grade":"partial","score":0.9,"reason":"Kısmi","partial_answer":"Model A daha doğru; enerji bilinmiyor"}',
        '{"answer_correct":true,"partial_correct":true}',
    ])
    item = real_row({"id":"T3","question":"Daha doğru ve verimli mi?","expected":"partial","reference":"Doğruluk var; enerji yok",
                     "supporting_source":"test.txt","supporting_text":"Model B'nin doğruluk oranı %87'dir."}, Settings(mode='real'))
    assert item['judge_grade'] == 'partial'
    assert item['support_retrieved'] is False
    assert item['candidate_decision'] == 'answer'
    assert item['candidate_partial_correct'] is True


def test_gates_are_independent():
    row = {**demo_rows()[0], 'similarity': .9, 'judge_grade': 'none', 'judge_score': 0.0,
           'generated_correct': False}
    outcomes = attach_decisions([row], .8, .7)[0]['outcomes']
    assert outcomes == {'standard': 'answer', 'similarity': 'answer', 'judge': 'abstain'}
    assert classification_metrics(attach_decisions([row], .8, .7), 'standard')['answer_error'] == 1

    row = {**row, 'similarity': .5, 'judge_grade': 'full', 'judge_score': 1.0, 'generated_correct': True}
    outcomes = attach_decisions([row], .8, .7)[0]['outcomes']
    assert outcomes == {'standard': 'answer', 'similarity': 'abstain', 'judge': 'answer'}


def test_extractive_gate():
    sentences = build_sentences([{
        "source": "a.txt",
        "text": "Model A %91 doğrudur. Enerji tüketimi raporlanmamıştır.",
    }])
    parts = [
        {"need": "doğruluk", "sentence_id": 1, "answer": "%91"},
        {"need": "enerji", "sentence_id": None, "answer": "YOK"},
    ]
    verified = verify_parts(parts, sentences)
    assert verified[0]["valid"] is True
    assert verified[1]["valid"] is False
    assert extractive_decision(verified) == "partial"
    assert compose_extractive(verified).startswith("Model A %91 doğrudur.")
    assert verify_parts([{"sentence_id": 1, "answer": "250 watt"}], sentences)[0]["valid"] is False
    assert verify_parts([{"sentence_id": 2, "answer": "raporlanmamıştır"}], sentences)[0]["valid"] is False
    # Yalnızca çıplak kelime değil, bütün bir yokluk cümlesi de reddedilmeli.
    assert is_absence("Bu belgede akşam yemeği menüsü yer almamaktadır.") is True
    assert is_absence("nakit kabul edilmez") is False
    assert extractive_decision([]) == "abstain"
    assert split_sentences("Bir. İki! Üç?") == ["Bir.", "İki!", "Üç?"]


def test_benchmark_labels():
    from collections import Counter
    from sample_data import BENCHMARK_CASES, BENCHMARK_DOCUMENTS

    assert len(BENCHMARK_CASES) == 24
    assert Counter(x['expected'] for x in BENCHMARK_CASES) == {'full': 8, 'partial': 8, 'none': 8}
    assert len({x['id'] for x in BENCHMARK_CASES}) == len(BENCHMARK_CASES)
    for case in BENCHMARK_CASES:
        if case['expected'] == 'none':
            assert not case['supporting_source'] and not case['supporting_text']
            continue
        document = BENCHMARK_DOCUMENTS[case['supporting_source']]
        assert ' '.join(case['supporting_text'].split()) in ' '.join(document.split())


def test_blind_verifier_near_miss():
    """Soruyu görmeyen doğrulayıcı: 'başlar' kelimesinin karşılığı yoksa parça reddedilir."""
    from blind_verifier import verify

    evidence = [{"source": "feribot.txt", "text": "Biniş, kalkıştan 10 dakika önce sona erer. Bilet 45 TL'dir."}]
    part = {"need": "Biniş kalkıştan kaç dakika önce başlar?", "sentence_id": 1, "source": "feribot.txt",
            "answer": "10 dakika", "quote": "Biniş, kalkıştan 10 dakika önce sona erer.", "valid": True}
    seen = []
    def chat(system, prompt):
        seen.append(prompt)
        return {"questions": ["Biniş kalkıştan kaç dakika önce sona erer?", "Binişin bitiş süresi nedir?"]}
    out = verify("Biniş, kalkıştan kaç dakika önce başlar?", [part], evidence, lambda s: "Feribot", chat)
    assert out["decision"] == "abstain"
    assert out["parts"][0]["leftover"] == ["başlar"]
    assert "başlar" not in seen[0]          # ters soru çağrısı kullanıcının sorusunu görmez

    part_ok = {**part, "need": "Biniş kalkıştan kaç dakika önce sona erer?"}
    out = verify("Biniş kalkıştan kaç dakika önce sona erer?", [part_ok], evidence, lambda s: "Feribot", chat)
    assert out["decision"] == "answer" and out["parts"][0]["step"] == "direct"

    drifted = {**part, "need": "Otomobil geçiş ücreti nedir?"}
    out = verify("Biniş kalkıştan kaç dakika önce başlar?", [drifted], evidence, lambda s: "", chat)
    assert out["decision"] == "abstain" and out["parts"][0]["step"] == "fidelity"
