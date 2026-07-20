"""
Command line runner for the Music Recommender Simulation.

Scores every profile against the catalog (src/recommender.py), then augments
the top recommendation with a Retrieval-Augmented Generation step: retrieve
relevant genre/mood context from data/knowledge_base.json (src/retriever.py)
and generate a grounded explanation from it (src/rag.py). Pass --query for a
free-text vibe instead of one of the built-in structured profiles.
"""

import argparse
import logging
import os

from src.rag import generate_explanation, infer_profile_from_query
from src.recommender import load_songs, recommend_songs
from src.retriever import KnowledgeRetriever, load_knowledge_base

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

KNOWLEDGE_BASE_PATH = "data/knowledge_base.json"


def _load_dotenv(path: str = ".env") -> None:
    """Load KEY=VALUE lines from a local .env file into os.environ, if present.

    Lets GEMINI_API_KEY live in a gitignored local file instead of shell history
    or source control. No-op (and no error) if the file doesn't exist — the app
    still runs fully offline via the fallback explanation path either way.
    """
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip())

# Named user preference profiles to run through the recommender.
# The first three are "normal" tastes; the last two are adversarial/edge
# cases designed to probe whether the scoring logic breaks or produces
# unexpected results (e.g. conflicting energy/mood signals, or preferences
# that don't exist anywhere in the catalog).
USER_PROFILES = {
    "High-Energy Pop": {"genre": "pop", "mood": "happy", "energy": 0.85},
    "Chill Lofi": {"genre": "lofi", "mood": "chill", "energy": 0.35, "likes_acoustic": True},
    "Deep Intense Rock": {"genre": "rock", "mood": "intense", "energy": 0.9, "likes_acoustic": False},
    # Adversarial: high energy target paired with a mood ("sad") that in
    # this catalog only shows up on low-energy songs. Tests whether the
    # scoring logic can reconcile contradictory signals or just averages
    # them into a mediocre, incoherent recommendation.
    "Adversarial: High-Energy Sad": {"genre": "pop", "mood": "sad", "energy": 0.9},
    # Adversarial: genre that doesn't exist in the catalog at all, plus a
    # mood that doesn't exist either. Tests whether score_song degrades
    # gracefully (falls back to energy/acoustic-only scoring) instead of
    # erroring or returning nonsense.
    "Adversarial: Nonexistent Genre/Mood": {"genre": "vaporwave", "mood": "ecstatic", "energy": 0.5, "likes_acoustic": True},
}


def run_profile(profile_name: str, user_prefs: dict, songs: list, retriever: KnowledgeRetriever, query_text: str = None) -> None:
    """Score a profile against the catalog, print the ranked list, then print a RAG-grounded explanation for #1."""
    recommendations = recommend_songs(user_prefs, songs, k=5)

    print("\n" + "=" * 50)
    print(f"PROFILE: {profile_name}  {user_prefs}")
    print("TOP RECOMMENDATIONS")
    print("=" * 50)
    for rank, (song, score, explanation) in enumerate(recommendations, start=1):
        print(f"\n{rank}. {song['title']} (Score: {score:.2f})")
        print(f"   Reasons: {explanation}")

    top_song, top_score, top_explanation = recommendations[0]
    top_reasons = [] if top_explanation == "no strong match found" else top_explanation.split(" and ")
    retrieval_query = query_text or f"{user_prefs.get('genre', '')} {user_prefs.get('mood', '')}".strip()

    if query_text:
        # Free text: no exact field to key off, so retrieval has to do real semantic work.
        retrieved_docs = retriever.retrieve(retrieval_query, top_k=3)
    else:
        # Structured profile: genre/mood are known exactly, so look them up directly
        # instead of risking a fuzzy TF-IDF mismatch (see retriever.retrieve_exact docstring).
        retrieved_docs = retriever.retrieve_exact(user_prefs.get("genre", "")) + retriever.retrieve_exact(user_prefs.get("mood", ""))
        if not retrieved_docs:
            retrieved_docs = retriever.retrieve(retrieval_query, top_k=3)

    grounded_explanation, source = generate_explanation(retrieval_query, top_song, top_score, top_reasons, retrieved_docs)
    confidence = retrieved_docs[0]["similarity"] if retrieved_docs else 0.0

    print(f"\n[RAG] source={source}  retrieval_confidence={confidence:.2f}")
    print(f"[RAG] {grounded_explanation}")
    print()


def main() -> None:
    parser = argparse.ArgumentParser(description="Music Recommender Simulation with a RAG-grounded explanation step.")
    parser.add_argument(
        "--query",
        type=str,
        default=None,
        help='Free-text vibe to interpret via retrieval, e.g. "rainy night studying, something mellow and acoustic"',
    )
    args = parser.parse_args()

    _load_dotenv()
    songs = load_songs("data/songs.csv")
    knowledge_base = load_knowledge_base(KNOWLEDGE_BASE_PATH)
    retriever = KnowledgeRetriever(knowledge_base)

    if args.query:
        user_prefs, _ = infer_profile_from_query(args.query, retriever)
        logger.info("Inferred profile from query %r: %s", args.query, user_prefs)
        run_profile(f'Free-text query: "{args.query}"', user_prefs, songs, retriever, query_text=args.query)
        return

    for profile_name, user_prefs in USER_PROFILES.items():
        run_profile(profile_name, user_prefs, songs, retriever)


if __name__ == "__main__":
    main()
