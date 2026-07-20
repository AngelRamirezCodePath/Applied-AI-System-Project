import pytest

from src.rag import MIN_RETRIEVAL_MARGIN_RATIO, generate_explanation, infer_profile_from_query
from src.retriever import KnowledgeRetriever, load_knowledge_base


@pytest.fixture(scope="module")
def retriever() -> KnowledgeRetriever:
    documents = load_knowledge_base("data/knowledge_base.json")
    return KnowledgeRetriever(documents)


def test_retrieve_exact_match_is_case_insensitive(retriever):
    docs = retriever.retrieve_exact("LoFi")
    assert len(docs) == 1
    assert docs[0]["topic"] == "lofi"
    assert docs[0]["similarity"] == 1.0


def test_retrieve_exact_no_match_returns_empty(retriever):
    assert retriever.retrieve_exact("vaporwave") == []
    assert retriever.retrieve_exact("") == []


def test_retrieve_empty_query_is_handled_gracefully(retriever):
    assert retriever.retrieve("") == []
    assert retriever.retrieve("   ") == []


def test_retrieve_returns_relevant_doc_for_study_query(retriever):
    docs = retriever.retrieve("quiet acoustic music for studying", top_k=3)
    assert docs, "expected at least one retrieved document"
    top_topics = {d["topic"] for d in docs}
    # "classical" and "chill" are both legitimately quiet/acoustic/study-friendly
    # in the knowledge base; retrieval on a tiny corpus is approximate, so this
    # checks relevance rather than one "correct" answer.
    assert top_topics & {"classical", "chill", "lofi", "ambient"}


def test_infer_profile_from_query_grounds_genre_and_mood(retriever):
    profile, docs = infer_profile_from_query(
        "rainy night studying, something mellow and acoustic", retriever
    )
    assert profile["genre"] == "lofi"
    assert profile["mood"] == "chill"
    assert profile["energy"] == pytest.approx(0.3)
    assert profile["likes_acoustic"] is True
    assert docs


def test_infer_profile_drops_ambiguous_mood_match(retriever):
    # "hype workout gym energy" scores several unrelated moods (romantic, sad,
    # nostalgic, euphoric) within ~6% of each other — a statistical tie, not a
    # real signal — so the profile should omit "mood" rather than guess one at
    # random, even though the top candidate clears the absolute floor.
    profile, docs = infer_profile_from_query("hype workout gym energy", retriever)
    mood_docs = sorted((d for d in docs if d["type"] == "mood"), key=lambda d: d["similarity"], reverse=True)
    assert len(mood_docs) >= 2
    assert mood_docs[0]["similarity"] < mood_docs[1]["similarity"] * MIN_RETRIEVAL_MARGIN_RATIO
    assert "mood" not in profile
    assert profile["genre"] == "EDM"
    assert profile["energy"] == pytest.approx(0.85)


def test_infer_profile_handles_empty_query(retriever):
    profile, docs = infer_profile_from_query("", retriever)
    assert docs == []
    assert "genre" not in profile
    assert "mood" not in profile
    assert profile["energy"] == pytest.approx(0.5)


def test_generate_explanation_falls_back_without_api_key(monkeypatch, retriever):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)

    song = {"title": "Library Rain", "artist": "Paper Lanterns", "genre": "lofi", "mood": "chill"}
    docs = retriever.retrieve_exact("lofi")

    explanation, source = generate_explanation("lofi chill", song, 4.93, ["matches your favorite genre (lofi)"], docs)

    assert source == "fallback"
    assert "Library Rain" in explanation
    assert explanation.strip() != ""


def test_generate_explanation_fallback_handles_no_retrieved_docs():
    song = {"title": "Island Drift", "artist": "Sunny Tides", "genre": "reggae", "mood": "relaxed"}
    explanation, source = generate_explanation("vaporwave ecstatic", song, 1.25, [], [])

    assert source == "fallback"
    assert "Island Drift" in explanation
