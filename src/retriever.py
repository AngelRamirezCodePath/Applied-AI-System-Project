"""
Retrieval component of the RAG pipeline.

Loads a small hand-written knowledge base (data/knowledge_base.json) describing
each genre and mood that appears in the song catalog, and retrieves the
documents most relevant to a free-text query using TF-IDF + cosine similarity.
This runs entirely offline (no API calls, no downloaded embedding models), so
retrieval is deterministic and reproducible for anyone who clones the repo.
"""

import json
import logging
from typing import Dict, List

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

logger = logging.getLogger(__name__)


def load_knowledge_base(path: str) -> List[Dict]:
    """Load the genre/mood knowledge base documents from a JSON file."""
    with open(path, encoding="utf-8") as f:
        documents = json.load(f)
    logger.info("Loaded %d knowledge base documents from %s", len(documents), path)
    return documents


class KnowledgeRetriever:
    """TF-IDF retriever over the genre/mood knowledge base."""

    def __init__(self, documents: List[Dict]):
        self.documents = documents
        self._vectorizer = TfidfVectorizer(stop_words="english")
        self._matrix = self._vectorizer.fit_transform(doc["text"] for doc in documents)

    def retrieve_exact(self, topic: str) -> List[Dict]:
        """Look up a KB doc by exact topic name (case-insensitive), e.g. genre='lofi'.

        Used when the caller already knows the precise genre/mood string (structured
        profiles), so retrieval doesn't need to guess and can't be thrown off by the
        TF-IDF similarity quirks that fuzzy search on a tiny corpus is prone to (e.g.
        "pop" vs "indie pop" both scoring high on a query that just says "pop").
        """
        if not topic:
            return []
        topic_lower = topic.lower()
        matches = [doc for doc in self.documents if doc["topic"].lower() == topic_lower]
        return [{**doc, "similarity": 1.0} for doc in matches]

    def retrieve(self, query: str, top_k: int = 3) -> List[Dict]:
        """Return up to top_k documents most similar to query, each tagged with a 'similarity' score."""
        if not query or not query.strip():
            logger.warning("Empty retrieval query; returning no documents")
            return []

        query_vector = self._vectorizer.transform([query])
        scores = cosine_similarity(query_vector, self._matrix)[0]
        ranked = sorted(zip(self.documents, scores), key=lambda pair: pair[1], reverse=True)

        results = [
            {**doc, "similarity": float(score)}
            for doc, score in ranked[:top_k]
            if score > 0
        ]
        logger.info(
            "Retrieved %d documents for query %r (top score=%.3f)",
            len(results),
            query,
            results[0]["similarity"] if results else 0.0,
        )
        return results
