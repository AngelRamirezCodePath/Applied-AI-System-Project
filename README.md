# 🎵 Music Recommender Simulation

## Project Summary

In this project you will build and explain a small music recommender system.

Your goal is to:

- Represent songs and a user "taste profile" as data
- Design a scoring rule that turns that data into recommendations
- Evaluate what your system gets right and wrong
- Reflect on how this mirrors real world AI recommenders

Replace this paragraph with your own summary of what your version does.

---

## How The System Works

Real systems like Spotify or TikTok rarely ask users to describe their taste directly — instead they infer a taste profile from behavior (likes, skips, replays, dwell time, playlist adds) and compare that profile against known attributes of each item (genre, tempo, mood, audio features, hashtags/topics). A recommendation is really just a similarity score between "what this user tends to engage with" and "what this item is," recomputed continuously as new behavior comes in. This simulation strips that down to the essentials: instead of inferring a taste profile from behavior, we take it as a given (`UserProfile`), and instead of a constantly updating model, we use a fixed scoring rule (`score_song` / `Recommender`) applied once to a static catalog. It prioritizes a small set of interpretable features rather than trying to capture everything a real system would — the goal is to make the *mechanism* (score → rank → recommend) visible, not to build something production-accurate.

**`Song` features used in this simulation:**
- `genre` — categorical, e.g. pop, lofi, jazz, ambient
- `mood` — categorical, e.g. happy, chill, intense, relaxed
- `energy` — numeric (0–1), perceived intensity
- `valence` — numeric (0–1), musical positivity, independent of energy
- `acousticness` — numeric (0–1), acoustic vs. produced/electronic sound
- `tempo_bpm`, `danceability` — tracked but not weighted heavily, since they largely echo what `energy` already captures in this catalog

**`UserProfile` information stored:**
- `favorite_genre` — categorical preference, compared against `Song.genre`
- `favorite_mood` — categorical preference, compared against `Song.mood`
- `target_energy` — numeric preference, compared by closeness (not raw magnitude) against `Song.energy`
- `likes_acoustic` — boolean preference, used to reward or de-emphasize `Song.acousticness`

**How the score is computed:** `Recommender`/`score_song` add up a genre-match bonus, a mood-match bonus, a closeness score for energy (`1 - abs(song.energy - target_energy)`, so being near the target matters more than being high or low), and an acousticness term that flips direction depending on `likes_acoustic`. Genre is weighted higher than mood, since a genre mismatch usually means the song isn't in the right category at all, while mood is a finer-grained preference layered on top.

**How songs are chosen:** every song in the catalog is scored independently (the *scoring rule*), then all songs are sorted by score and the top `k` are returned (the *ranking rule*) — keeping these as two separate steps means the scoring logic can be reused for other purposes (like explaining a single recommendation) without being tied to how the final list is assembled.

### Algorithm Recipe (finalized)

For a given `Song` and `UserProfile`:

```
score = 0

if song.genre == user.favorite_genre:
    score += 2.0                                   # genre match

if song.mood == user.favorite_mood:
    score += 1.5                                   # mood match

energy_closeness = 1 - abs(song.energy - user.target_energy)
score += energy_closeness * 1.0                    # reward closeness, not magnitude

if user.likes_acoustic:
    score += song.acousticness * 0.5
else:
    score += (1 - song.acousticness) * 0.5

# tempo_bpm and danceability are tracked but not weighted —
# they largely re-measure what `energy` already captures in this catalog.
# valence is tracked but not yet part of the score (see Bias & Limitations below).
```

Recommend: score every song in the catalog, sort descending, return the top `k`.

### Bias & Limitations We Expect

- **Genre is weighted higher than mood, but genre matching is exact-string-only.** A user who likes "hip hop" gets zero genre credit from an energetically similar metal or EDM track — the system can't recognize "songs that feel like hip hop," only songs literally tagged `hip hop`. This means the recipe may under-recommend great mood/energy matches simply because the genre label differs, and over-recommend a mediocre song purely because its genre tag matches.
- **Small catalogs make genre sparse.** With many genres and only 1–3 songs per genre, genre matches are rare, which pushes more of the effective differentiation onto `energy` and `acousticness` than the weights alone would suggest.
- **`energy` and `acousticness` (and to a lesser extent `tempo_bpm`) are inversely correlated in this catalog**, so the acousticness term and the energy-closeness term can reinforce each other rather than adding independent information — a user's "intensity" preference may be getting double-counted rather than genuinely triangulated from two different signals.
- **`valence` (musical positivity) isn't in the score at all yet**, so the system can't currently tell a happy-sounding song from a sad one at the same energy level, and a `UserProfile` has no way to express valence preference or indifference.
- **No behavioral signal (likes, skips, replays) feeds into `UserProfile`.** The profile is static and hand-authored, so the system can't adapt after a user rejects a recommendation — unlike real-world recommenders, which continuously update the taste profile from engagement.

---

## Getting Started

### Setup

1. Create a virtual environment (optional but recommended):

   ```bash
   python -m venv .venv
   source .venv/bin/activate      # Mac or Linux
   .venv\Scripts\activate         # Windows

2. Install dependencies

```bash
pip install -r requirements.txt
```

3. Run the app:

```bash
python -m src.main
```

### Running Tests

Run the starter tests with:

```bash
pytest
```

You can add more tests in `tests/test_recommender.py`.

---

## Sample Recommendation Output

Output of `python -m src.main` for the default profile (`genre=pop, mood=happy, energy=0.8`):

```
Loading songs from data/songs.csv...
Loaded songs: 18

==================================================
TOP RECOMMENDATIONS
==================================================

1. Sunrise City (Score: 4.48)
   Reasons: matches your favorite genre (pop) and matches your favorite mood (happy) and has an energy level close to what you like

2. Gym Hero (Score: 2.87)
   Reasons: matches your favorite genre (pop) and has an energy level close to what you like

3. Rooftop Lights (Score: 2.46)
   Reasons: matches your favorite mood (happy) and has an energy level close to what you like

4. Night Drive Loop (Score: 0.95)
   Reasons: has an energy level close to what you like

5. Concrete Bloom (Score: 0.91)
   Reasons: has an energy level close to what you like
```

**Screenshot or video** *(optional)*: <!-- Insert a screenshot or demo video link here -->

---

## Experiments You Tried

Use this section to document the experiments you ran. For example:

- What happened when you changed the weight on genre from 2.0 to 0.5
- What happened when you added tempo or valence to the score
- How did your system behave for different types of users

---

## Limitations and Risks

Summarize some limitations of your recommender.

Examples:

- It only works on a tiny catalog
- It does not understand lyrics or language
- It might over favor one genre or mood

You will go deeper on this in your model card.

---

## Reflection

Read and complete `model_card.md`:

[**Model Card**](model_card.md)

Write 1 to 2 paragraphs here about what you learned:

- about how recommenders turn data into predictions
- about where bias or unfairness could show up in systems like this



