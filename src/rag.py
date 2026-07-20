"""
Retrieval-Augmented Generation layer for the Music Recommender Simulation.

Two things happen here, both grounded in the retrieved knowledge base docs
rather than a hardcoded genre/mood map:

1. infer_profile_from_query — turns a free-text "vibe" (e.g. "rainy night
   studying, something mellow") into a structured user_prefs dict the
   existing score_song/recommend_songs logic already understands.
2. generate_explanation — writes a short natural-language explanation of the
   top recommendation, grounded in the retrieved genre/mood context so it
   can't invent facts about songs/genres that aren't in the catalog or KB.
   Uses the Gemini API (via GEMINI_API_KEY) when available; otherwise falls
   back to a deterministic template so the app still runs offline and
   reproducibly with no API key required.
"""

import logging
import os
from typing import Dict, List, Optional, Tuple

from src.retriever import KnowledgeRetriever

logger = logging.getLogger(__name__)

try:
    from google import genai
except ImportError:  # optional dependency — offline fallback still works without it
    genai = None

# "-latest" alias tracks whatever Google currently GAs behind it (Gemini 3.5
# Flash as of mid-2026), so this doesn't silently break on the next model
# rotation the way pinning e.g. gemini-2.0-flash did when it was retired.
DEFAULT_MODEL = os.environ.get("GEMINI_MODEL", "gemini-flash-latest")

# These keyword sets are a lightweight heuristic layer, NOT retrieval — genre/mood
# inference is grounded in the KB via retrieval, but energy/acousticness have no
# per-song KB doc to retrieve, so we estimate them from query wording instead.
ENERGY_HIGH_KEYWORDS = {
    "workout", "gym", "hype", "pump", "party", "rave", "intense", "run",
    "running", "cardio", "upbeat", "energetic",
}
ENERGY_LOW_KEYWORDS = {
    "chill", "calm", "relax", "relaxed", "quiet", "mellow", "slow", "sleepy",
    "study", "studying", "rain", "rainy", "night", "wind", "down",
}
ACOUSTIC_KEYWORDS = {"acoustic", "unplugged", "guitar", "piano", "natural", "live"}
ELECTRONIC_KEYWORDS = {"electronic", "synth", "digital", "produced", "techno", "edm"}

# A fixed similarity floor can't tell signal from noise here: for "hype workout
# gym energy", the top mood doc ("romantic") scores 0.109, and for "rainy night
# studying", the top mood doc ("chill", the right answer) scores only 0.107 —
# nearly identical raw scores. What actually differs is whether the top doc
# meaningfully leads the runner-up of the same type: chill beats its runner-up
# ("nostalgic", 0.085) by 26%, while romantic barely beats its runner-up
# ("sad"/"nostalgic"/"euphoric", ~0.103) by 6% — five moods effectively tied,
# i.e. noise. So confidence is judged by margin over the runner-up, not by an
# absolute score, plus a low floor to reject near-zero matches outright.
MIN_RETRIEVAL_CONFIDENCE = 0.08
MIN_RETRIEVAL_MARGIN_RATIO = 1.10


def _pick_confident_doc(docs: List[Dict], doc_type: str) -> Optional[Dict]:
    """Return the top doc of doc_type if it clears the floor and leads the runner-up, else None."""
    candidates = sorted((d for d in docs if d["type"] == doc_type), key=lambda d: d["similarity"], reverse=True)
    if not candidates:
        return None
    top = candidates[0]
    if top["similarity"] < MIN_RETRIEVAL_CONFIDENCE:
        logger.info("Dropping low-confidence %s match %r (similarity=%.3f)", doc_type, top["topic"], top["similarity"])
        return None
    if len(candidates) > 1:
        runner_up = candidates[1]["similarity"]
        if runner_up > 0 and top["similarity"] < runner_up * MIN_RETRIEVAL_MARGIN_RATIO:
            logger.info(
                "Dropping ambiguous %s match %r (similarity=%.3f, runner-up %r=%.3f)",
                doc_type, top["topic"], top["similarity"], candidates[1]["topic"], runner_up,
            )
            return None
    return top


def infer_profile_from_query(
    query: str, retriever: KnowledgeRetriever, top_k: int = None
) -> Tuple[Dict, List[Dict]]:
    """Retrieve KB docs relevant to a free-text query and turn them into a user_prefs dict."""
    # Pull the whole corpus back (it's tiny) so genre/mood confidence can be judged
    # against the true runner-up of the same type, not just whatever top_k happened to include.
    docs = retriever.retrieve(query, top_k=top_k or len(retriever.documents))

    genre_doc = _pick_confident_doc(docs, "genre")
    mood_doc = _pick_confident_doc(docs, "mood")

    profile: Dict = {}
    if genre_doc:
        profile["genre"] = genre_doc["topic"]
    if mood_doc:
        profile["mood"] = mood_doc["topic"]

    words = set(query.lower().split())
    if words & ENERGY_HIGH_KEYWORDS:
        profile["energy"] = 0.85
    elif words & ENERGY_LOW_KEYWORDS:
        profile["energy"] = 0.3
    else:
        profile["energy"] = 0.5

    if words & ACOUSTIC_KEYWORDS:
        profile["likes_acoustic"] = True
    elif words & ELECTRONIC_KEYWORDS:
        profile["likes_acoustic"] = False

    return profile, docs


def _get_client():
    """Return a Gemini client if the SDK is installed and an API key is set, else None."""
    if genai is None:
        return None
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        return None
    return genai.Client(api_key=api_key)


def _fallback_explanation(song: Dict, score: float, reasons: List[str], retrieved_docs: List[Dict]) -> str:
    """Deterministic, offline explanation used when no LLM is available or the call fails."""
    reason_str = " and ".join(reasons) if reasons else "no strong rule-based match"
    if retrieved_docs:
        context_line = retrieved_docs[0]["text"]
    else:
        context_line = "No closely related genre/mood background was found for this request."
    return (
        f"Top pick: \"{song['title']}\" by {song['artist']} (score {score:.2f}) — {reason_str}. "
        f"Related context: {context_line}"
    )


def generate_explanation(
    query_text: str,
    song: Dict,
    score: float,
    reasons: List[str],
    retrieved_docs: List[Dict],
) -> Tuple[str, str]:
    """Generate a grounded explanation for the top recommendation.

    Returns (explanation, source) where source is "llm" or "fallback" so callers
    can log/display which path actually produced the text.
    """
    fallback = _fallback_explanation(song, score, reasons, retrieved_docs)

    client = _get_client()
    if client is None:
        logger.info("No GEMINI_API_KEY / google-genai SDK available; using offline fallback explanation")
        return fallback, "fallback"

    context = "\n".join(f"- {d['topic']} ({d['type']}): {d['text']}" for d in retrieved_docs) or "(no relevant context retrieved)"
    prompt = (
        "You are explaining a music recommendation to a user of a small recommender demo.\n"
        f"User request: {query_text}\n"
        f"Recommended song: \"{song['title']}\" by {song['artist']} "
        f"(genre={song['genre']}, mood={song['mood']}, score={score:.2f})\n"
        f"Rule-based reasons this song scored well: {', '.join(reasons) if reasons else 'none'}\n"
        f"Retrieved background context:\n{context}\n\n"
        "Using ONLY the background context and song attributes above (do not invent facts about "
        "the song, genre, or artist), write a warm 2-3 sentence explanation of why this song fits "
        "the request."
    )

    try:
        response = client.models.generate_content(model=DEFAULT_MODEL, contents=prompt)
        text = (response.text or "").strip()
        if not text:
            raise ValueError("LLM returned an empty completion")
        return text, "llm"
    except Exception:
        logger.exception("LLM explanation generation failed; falling back to offline template")
        return fallback, "fallback"
