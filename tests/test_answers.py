from types import SimpleNamespace

from src.gold import hybrid_retriever as retriever
from src.platinum.rag_qa import _flag_ungrounded_codes
from src.silver import multilingual_processor as silver

SOURCE = '<knowledge id="1">\nVoir la norme NF EN 13670 et le DTU 21.\n</knowledge>'


def test_special_spaces_do_not_trigger_a_warning():
    answer, flagged = _flag_ungrounded_codes("Selon la NF EN\u202f13670 [SOURCE 1].", SOURCE)
    assert flagged == []
    assert answer == "Selon la NF EN 13670 [SOURCE 1]."


def test_invented_norm_is_still_flagged():
    _, flagged = _flag_ungrounded_codes("Selon le DTU\u202f99.9 [SOURCE 1].", SOURCE)
    assert len(flagged) == 1


def _result(doc, index, id_):
    return {"id": id_, "metadata": {"doc_id": doc, "chunk_index": index, "modality": "text"}}


def test_following_passage_replaces_the_weakest_other_document(monkeypatch):
    point = SimpleNamespace(id="a1", payload={"doc_id": "a", "chunk_index": 1, "text": "suite"})
    monkeypatch.setattr(retriever.QDRANT_CLIENT, "scroll", lambda **k: ([point], None), raising=False)
    results = [_result("a", 0, "a0"), _result("b", 4, "b4"), _result("c", 2, "c2"), _result("a", 2, "a2")]
    assert [r["id"] for r in retriever.add_following_passages(results, 1)] == ["a0", "a1", "b4", "a2"]


def test_interrupted_document_leaves_no_chunk(monkeypatch):
    calls, inserted = [], []

    def embed(text):
        calls.append(text)
        if len(calls) == 2:
            raise RuntimeError("interrupted")
        return [0.0]

    collection = SimpleNamespace(find_one=lambda q: None, insert_many=inserted.extend, insert_one=inserted.append)
    monkeypatch.setattr(silver, "MONGO_CORE", SimpleNamespace(chunks_collection=collection))
    monkeypatch.setattr(silver, "EMBEDDING_CORE", SimpleNamespace(get_embedding=embed))
    monkeypatch.setattr(silver, "MAX_TOKENS", 100)
    monkeypatch.setattr(silver, "generate_domain_abstract", lambda *a: {"summary": "s", "primary_topic": "t"})
    text = "\n\n".join(f"Paragraphe {i} sur le coffrage. " * 12 for i in range(6))
    message, count = silver.process_document_ultra_light({"document_id": "d", "raw_text": text, "language": "fr"})
    assert "Error" in message and count == 0 and len(calls) == 2
    assert inserted == []
