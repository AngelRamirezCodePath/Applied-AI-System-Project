# 🎵 VibeMatch: RAG-Grounded Music Recommender

## Original Project

This extends **Music Recommender Simulation**, a Modules 1–3 mini-project. The original goal was to represent songs and a user "taste profile" as data, design a hand-weighted scoring rule (`score_song`) that turns genre/mood/energy/acousticness matches into a ranked top-5 list, and evaluate the rule against both normal and adversarial taste profiles. It had no retrieval, no free-text input, and no generated explanations — every profile was a hardcoded dict, and every explanation was a templated string built from which conditionals fired.

## Summary

VibeMatch keeps that scoring engine untouched and adds a **Retrieval-Augmented Generation (RAG)** layer on top of it. A user can now describe a vibe in plain English (`"rainy night studying, something mellow and acoustic"`) instead of filling out exact fields; the system retrieves relevant genre/mood knowledge from a small hand-written knowledge base to interpret that text into a structured profile, runs it through the original scoring rule, and then generates a natural-language explanation of the #1 pick that's grounded in the retrieved context rather than invented. It matters because it's a small, inspectable model of how real recommenders (and RAG systems generally) combine a deterministic ranking core with a retrieval-grounded generation layer — and because building it surfaced a real retrieval failure mode (a confidently-wrong keyword match) that had to be caught and fixed with a guardrail, which is the kind of reliability problem production RAG systems hit constantly.

---

## Architecture Overview

Full diagram source: [`diagrams/architecture.mmd`](diagrams/architecture.mmd)

![Architecture Diagram](assets/architecture.png)

**Two ways in, one pipeline:**

- **Structured profile** (`{"genre": "lofi", "mood": "chill", ...}`) — the five demo profiles from the original project, genre/mood already exact.
- **Free-text vibe** (`--query "..."`) — new in this version; no exact fields exist yet.

**What happens next, regardless of entry point:**

1. **Retrieval** (`src/retriever.py`) — `KnowledgeRetriever` looks up relevant docs in `data/knowledge_base.json` (28 short docs, one per genre and one per mood that appears in the catalog). Structured profiles use `retrieve_exact()` — a direct topic lookup, since the genre/mood string is already known. Free-text queries use `retrieve()` — TF-IDF + cosine similarity over the whole KB, since there's no exact field to key off.
2. **Query interpretation** (`src/rag.py`) — for free text, `infer_profile_from_query()` turns retrieved docs into `genre`/`mood` fields, and a small keyword heuristic (not retrieval) estimates `energy`/`likes_acoustic` from words like "chill" or "workout". A confidence guardrail (`_pick_confident_doc()`) drops a genre/mood match unless it both clears an absolute floor **and** leads the runner-up candidate by 10%+ — see **Design Decisions** for why a simple floor wasn't enough.
3. **Scoring and ranking** (`src/recommender.py`, unchanged from the original project) — `score_song` and `recommend_songs` do the same weighted sum + `heapq.nlargest` they always did.
4. **Grounded generation** (`src/rag.py: generate_explanation()`) — writes a short explanation of the #1 pick. If `GEMINI_API_KEY` is set, Gemini (`gemini-flash-latest`) generates it, explicitly instructed to use *only* the retrieved context and song attributes. If the key isn't set, or the call fails for any reason, a deterministic template does the same job offline — logged, not silent.
5. **Reliability layer** (dashed lines in the diagram) — 11 automated `pytest` tests exercise retrieval, interpretation, and the fallback path; `logging` records every retrieval score, every dropped low-confidence match, and every LLM fallback trigger, so failures are visible in the console output rather than hidden.

---

## Getting Started

### Setup

1. Create a virtual environment (optional but recommended):

   ```bash
   python -m venv .venv
   source .venv/bin/activate      # Mac or Linux
   .venv\Scripts\activate         # Windows
   ```

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. *(Optional)* Enable live Gemini-generated explanations by copying `.env.example` to `.env` and filling in your key:

   ```bash
   cp .env.example .env
   # then edit .env and set GEMINI_API_KEY=...
   ```

   `.env` is gitignored — the key never gets committed. **Without this step the app still runs fully offline**, using a deterministic fallback template instead of a live LLM call, so setup works even with zero API keys.

4. Run the app against the five built-in demo profiles:

   ```bash
   python -m src.main
   ```

5. Or describe a vibe in plain English instead:

   ```bash
   python -m src.main --query "rainy night studying, something mellow and acoustic"
   ```

### Running Tests

```bash
pytest
```

`tests/test_recommender.py` covers the original scoring/ranking logic; `tests/test_rag.py` covers retrieval, query interpretation, the confidence guardrail, and both the live-LLM and offline-fallback generation paths.

---

## Sample Interactions

**1. Structured profile (`python -m src.main`), "Chill Lofi" profile — offline fallback path:**

```
PROFILE: Chill Lofi  {'genre': 'lofi', 'mood': 'chill', 'energy': 0.35, 'likes_acoustic': True}
TOP RECOMMENDATIONS
==================================================

1. Library Rain (Score: 4.93)
   Reasons: matches your favorite genre (lofi) and matches your favorite mood (chill) and has an energy level close to what you like and has an acoustic sound you tend to enjoy

2. Midnight Coding (Score: 4.71)
   Reasons: matches your favorite genre (lofi) and matches your favorite mood (chill) and has an energy level close to what you like and has an acoustic sound you tend to enjoy

[RAG] source=fallback  retrieval_confidence=1.00
[RAG] Top pick: "Library Rain" by Paper Lanterns (score 4.93) — matches your favorite genre (lofi) and matches your favorite mood (chill) and has an energy level close to what you like and has an acoustic sound you tend to enjoy. Related context: Lofi is low-fidelity, mellow, beat-driven music built for background listening during focused or relaxed activities like studying, coding, reading, or rainy-day downtime. It leans toward low-to-moderate energy and higher acousticness or warm, textured production.
```

**2. Free-text query, successful retrieval-grounded interpretation:**

```
$ python -m src.main --query "rainy night studying, something mellow and acoustic"

PROFILE: Free-text query: "rainy night studying, something mellow and acoustic"  {'genre': 'lofi', 'mood': 'chill', 'energy': 0.3, 'likes_acoustic': True}
TOP RECOMMENDATIONS
==================================================

1. Library Rain (Score: 4.83)
   Reasons: matches your favorite genre (lofi) and matches your favorite mood (chill) and has an energy level close to what you like and has an acoustic sound you tend to enjoy

[RAG] source=fallback  retrieval_confidence=0.29
[RAG] Top pick: "Library Rain" by Paper Lanterns (score 4.83) — ... Related context: Lofi is low-fidelity, mellow, beat-driven music built for background listening during focused or relaxed activities like studying, coding, reading, or rainy-day downtime. It leans toward low-to-moderate energy and higher acousticness or warm, textured production.
```

Note the query never says "lofi" or "chill" literally — those fields were inferred entirely from retrieval over the knowledge base.

**3. Free-text query, ambiguous mood correctly dropped by the guardrail:**

```
$ python -m src.main --query "hype workout gym energy"

PROFILE: Free-text query: "hype workout gym energy"  {'genre': 'EDM', 'energy': 0.85}
TOP RECOMMENDATIONS
==================================================

1. Neon Pulse Rave (Score: 2.80)
   Reasons: matches your favorite genre (EDM) and has an energy level close to what you like

[RAG] source=fallback  retrieval_confidence=0.16
[RAG] Top pick: "Neon Pulse Rave" by DJ Kilowatt (score 2.80) — matches your favorite genre (EDM) and has an energy level close to what you like. Related context: EDM (electronic dance music) is built for high-energy dancing and euphoric peaks, common at parties or raves. It sits at very high energy, high danceability, and essentially no acousticness.
```

Genre (`EDM`) was inferred confidently, but the top mood candidate ("romantic," similarity 0.109) was only 6% ahead of several unrelated runners-up — a statistical tie, not a real signal — so the guardrail dropped it rather than forcing a wrong mood into the profile. See **Testing Summary** for how this was found.

All three examples above ran with no `GEMINI_API_KEY` set, which is why `source=fallback` — the same commands produce `source=llm` with a Gemini-generated (rather than templated) explanation once a key is configured in `.env`.

---

## Design Decisions

- **TF-IDF over embeddings for retrieval.** A 28-document knowledge base doesn't need a downloaded embedding model — `scikit-learn`'s `TfidfVectorizer` + cosine similarity runs instantly, offline, with no model download, and is fully deterministic (same query always returns the same ranking). The trade-off is real: TF-IDF only sees literal word overlap, not meaning, so query wording that doesn't share vocabulary with the KB (e.g. "gym" vs. a doc that says "exercise") gets weak signal. That trade-off is acceptable here because the whole point is a small, inspectable system, not production-grade semantic search.
- **Exact lookup for structured profiles, fuzzy retrieval only for free text.** Early testing showed TF-IDF retrieval for a query like `"pop happy"` sometimes surfaced the **"indie pop"** doc instead of **"pop"**, because the indie-pop doc's text happens to repeat the word "pop" more often. Since structured profiles already know the exact genre/mood string, there's no reason to risk that — `retrieve_exact()` does a direct topic match, and fuzzy `retrieve()` is reserved for free text, where no exact field exists to match against.
- **Margin-over-runner-up, not a fixed similarity floor, for confidence.** A fixed threshold can't tell signal from noise on this corpus: the correct match for "rainy night studying" ("chill," 0.107) and a wrong match for "hype workout gym energy" ("romantic," 0.109) score almost identically in absolute terms. What actually differs is that "chill" clearly leads its runner-up (26% ahead) while "romantic" barely edges out four other moods (6% ahead — a near-tie). `_pick_confident_doc()` requires both a low absolute floor and a 10%+ margin over the runner-up before accepting a match.
- **Gemini as an optional layer, template as the reliable default.** The rubric requires the app to run correctly and reproducibly for anyone who clones it — that can't depend on an API key existing. `generate_explanation()` always has a deterministic fallback path built from the same retrieved context an LLM would see, so the offline and LLM paths are never contradictory, just different in fluency. A key only upgrades the explanation's writing quality, never its accuracy.
- **`.env` + `.gitignore`, not hardcoded keys.** `GEMINI_API_KEY` is read from the environment (optionally via a local `.env` loaded by a ~10-line zero-dependency loader in `main.py`), and `.env` is gitignored — so a real key never ends up in source control or shell history captured by a screen recording.

---

## Testing Summary

**Automated tests:** 11/11 pytest tests pass — 2 for the original scoring/ranking logic (`test_recommender.py`), 9 new ones for retrieval, query interpretation, the confidence guardrail, and both generation paths (`test_rag.py`), including one that forces `GEMINI_API_KEY` to be unset so the fallback path is tested deterministically in CI regardless of the local environment.

**What worked:**
- `retrieve_exact()` correctly grounds every structured profile in the right genre/mood doc (confidence 1.00 in all 5 demo profiles).
- Free-text interpretation correctly inferred `genre=lofi, mood=chill, energy=0.3, likes_acoustic=True` from `"rainy night studying, something mellow and acoustic"` with no literal field names in the query.
- The offline fallback and, once tested with a real key, the live Gemini path both produced grounded, non-hallucinated explanations — the Gemini version for the adversarial "High-Energy Sad" profile even explicitly named the contradiction ("while a sad mood typically calls for slow ... this song features an intense mood"), which the template version can't do since it just concatenates text.
- The `"Adversarial: Nonexistent Genre/Mood"` profile (`genre=vaporwave, mood=ecstatic`) degrades safely end-to-end: `retrieve_exact()` returns nothing, `retrieval_confidence=0.00`, and the explanation honestly states no related context was found instead of fabricating one.

**What didn't work, until fixed:**
- The first version of the confidence check used a single fixed similarity floor (0.15). Manually testing `"hype workout gym energy"` showed it would have accepted "romantic" as the inferred mood — a coincidental near-tie among five unrelated moods, not a real match. Comparing it against the legitimate "chill" match for a different query (nearly the same raw score) showed a fixed floor literally cannot distinguish the two cases; only the margin-over-runner-up check can. See **Design Decisions**.
- TF-IDF's "indie pop" vs. "pop" confusion (above) was only caught by actually running the structured demo profiles and reading the retrieved context in the output, not by unit tests alone — a reminder that retrieval quality has to be eyeballed, not just asserted against.

**What I'd still improve:** the 28-document KB is small enough that TF-IDF occasionally has no strong signal at all for a mood (as with the workout query) — a larger KB or a real embedding model would reduce how often the guardrail has to fall back to "no opinion." There's also no automated eval of the live-Gemini explanation text itself (only manual spot checks) — a next step would be a small rubric-based check (e.g., does the explanation only reference facts present in the retrieved context) run against a fixed set of queries.

---

## Reflection

The graded responsible-AI reflection — how I collaborated with AI, one helpful and one flawed AI suggestion, and this system's limitations — is in [`model_card.md`](model_card.md), not here.
