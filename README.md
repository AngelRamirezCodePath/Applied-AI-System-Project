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

`src/main.py` now runs the recommender against five named `user_prefs` dictionaries in one pass: three "normal" taste profiles and two adversarial/edge-case profiles designed to probe the scoring logic. Full output of `python -m src.main`:

```
Loading songs from data/songs.csv...
Loaded songs: 18

==================================================
PROFILE: High-Energy Pop  {'genre': 'pop', 'mood': 'happy', 'energy': 0.85}
TOP RECOMMENDATIONS
==================================================

1. Sunrise City (Score: 4.47)
   Reasons: matches your favorite genre (pop) and matches your favorite mood (happy) and has an energy level close to what you like

2. Gym Hero (Score: 2.92)
   Reasons: matches your favorite genre (pop) and has an energy level close to what you like

3. Rooftop Lights (Score: 2.41)
   Reasons: matches your favorite mood (happy) and has an energy level close to what you like

4. Storm Runner (Score: 0.94)
   Reasons: has an energy level close to what you like

5. Night Drive Loop (Score: 0.90)
   Reasons: has an energy level close to what you like


==================================================
PROFILE: Chill Lofi  {'genre': 'lofi', 'mood': 'chill', 'energy': 0.35, 'likes_acoustic': True}
TOP RECOMMENDATIONS
==================================================

1. Library Rain (Score: 4.93)
   Reasons: matches your favorite genre (lofi) and matches your favorite mood (chill) and has an energy level close to what you like and has an acoustic sound you tend to enjoy

2. Midnight Coding (Score: 4.79)
   Reasons: matches your favorite genre (lofi) and matches your favorite mood (chill) and has an energy level close to what you like and has an acoustic sound you tend to enjoy

3. Focus Flow (Score: 3.34)
   Reasons: matches your favorite genre (lofi) and has an energy level close to what you like and has an acoustic sound you tend to enjoy

4. Spacewalk Thoughts (Score: 2.89)
   Reasons: matches your favorite mood (chill) and has an energy level close to what you like and has an acoustic sound you tend to enjoy

5. Coffee Shop Stories (Score: 1.43)
   Reasons: has an energy level close to what you like and has an acoustic sound you tend to enjoy


==================================================
PROFILE: Deep Intense Rock  {'genre': 'rock', 'mood': 'intense', 'energy': 0.9, 'likes_acoustic': False}
TOP RECOMMENDATIONS
==================================================

1. Storm Runner (Score: 4.94)
   Reasons: matches your favorite genre (rock) and matches your favorite mood (intense) and has an energy level close to what you like

2. Gym Hero (Score: 2.94)
   Reasons: matches your favorite mood (intense) and has an energy level close to what you like

3. Neon Pulse Rave (Score: 1.43)
   Reasons: has an energy level close to what you like

4. Iron Collapse (Score: 1.42)
   Reasons: has an energy level close to what you like

5. Sunrise City (Score: 1.33)
   Reasons: has an energy level close to what you like


==================================================
PROFILE: Adversarial: High-Energy Sad  {'genre': 'pop', 'mood': 'sad', 'energy': 0.9}
TOP RECOMMENDATIONS
==================================================

1. Gym Hero (Score: 2.97)
   Reasons: matches your favorite genre (pop) and has an energy level close to what you like

2. Sunrise City (Score: 2.92)
   Reasons: matches your favorite genre (pop) and has an energy level close to what you like

3. Broken Porch Light (Score: 1.90)
   Reasons: matches your favorite mood (sad)

4. Storm Runner (Score: 0.99)
   Reasons: has an energy level close to what you like

5. Neon Pulse Rave (Score: 0.95)
   Reasons: has an energy level close to what you like


==================================================
PROFILE: Adversarial: Nonexistent Genre/Mood  {'genre': 'vaporwave', 'mood': 'ecstatic', 'energy': 0.5, 'likes_acoustic': True}
TOP RECOMMENDATIONS
==================================================

1. Coffee Shop Stories (Score: 1.31)
   Reasons: has an energy level close to what you like and has an acoustic sound you tend to enjoy

2. Focus Flow (Score: 1.29)
   Reasons: has an energy level close to what you like and has an acoustic sound you tend to enjoy

3. Library Rain (Score: 1.28)
   Reasons: has an energy level close to what you like and has an acoustic sound you tend to enjoy

4. Midnight Coding (Score: 1.27)
   Reasons: has an energy level close to what you like and has an acoustic sound you tend to enjoy

5. Island Drift (Score: 1.25)
   Reasons: has an energy level close to what you like
```

**What the adversarial profiles revealed:**

- **"High-Energy Sad" (`genre=pop, mood=sad, energy=0.9`)** combines signals that don't co-occur in the catalog (the only `sad`-mood song, *Broken Porch Light*, has energy 0.30). The scoring logic doesn't detect the contradiction — it just adds the mood bonus and the (low) energy-closeness term independently, so *Broken Porch Light* still cracks the top 5 at #3 purely on its mood match, ahead of *Storm Runner*, which is a much closer energy fit but shares no genre or mood. This shows the additive model can't distinguish "genuinely well-rounded match" from "sum of two unrelated partial matches" — it doesn't get tricked into crashing or erroring, but it does produce a top 5 that's arguably less coherent than what a human would pick for someone who wants energetic *and* sad music (an inherently contradictory ask).
- **"Nonexistent Genre/Mood" (`genre=vaporwave, mood=ecstatic`)** — neither value exists anywhere in `data/songs.csv`. `score_song` degrades gracefully: the genre and mood conditionals simply never fire (no error, no crash), so the ranking falls back entirely to `energy` closeness and `acousticness`. The result is a reasonable, if generic, list of calm/acoustic songs near the target energy — proof the system fails safe rather than fails loud when preferences don't match the catalog vocabulary.

**Screenshot or video** *(optional)*: <!-- Insert a screenshot or demo video link here -->

---

## Experiments You Tried

### Weight Shift: energy ×2 (1.0 → 2.0), genre ×0.5 (2.0 → 1.0)

Changed in `score_song` (`src/recommender.py`): genre-match bonus `2.0 → 1.0`, energy-closeness multiplier `1.0 → 2.0`. Verified the math stays valid before running: `energy_closeness = 1 - abs(song.energy - user.energy)` is always in `[0, 1]` since both `energy` values are bounded 0–1, so doubling its weight only moves its max contribution from 1.0 to 2.0 — no risk of negative or out-of-range scores. Genre's max contribution simply drops from 2.0 to 1.0. Reran `python -m src.main` against all five profiles; genre/mood bonuses and the ranking logic (`heapq.nlargest`) were untouched.

**What changed:**
- **High-Energy Pop** — *Rooftop Lights* (mood match + close energy, no genre match) jumped from #3 to #2, passing *Gym Hero* (genre match + close energy, no mood match). With energy weighted higher, a strong energy match now outweighs a genre match when mood is also on your side — genre alone is no longer enough to guarantee the #2 spot.
- **Chill Lofi** — *Spacewalk Thoughts* (mood + energy match, no genre) rose from #4 to #3, ahead of *Focus Flow* (genre + energy match, no mood). Same pattern: energy weight now lets a mood+energy song outrank a genre+energy song.
- **Deep Intense Rock / Adversarial: High-Energy Sad** — top-3 order was unchanged; scores shifted up but the relative ranking held because these profiles' top songs already had close energy matches, so nothing new overtook them.
- **Adversarial: Nonexistent Genre/Mood** — since genre/mood never match here anyway, this profile is scored purely on the (now-doubled) energy term and acousticness. The ranking reshuffled — *Island Drift* (energy 0.48, closer to the 0.5 target) overtook the previous leaders, since energy closeness now dominates the score more heavily than acousticness does.

**Accuracy vs. difference:** the recommendations are *different*, not obviously *more accurate*. Reweighting toward energy makes sense for a user who cares more about "does this feel right" than "is this literally my genre," but it also makes genre-only matches easier to bump out of the top ranks — for a user who explicitly picked a favorite genre, that's arguably a regression. Whether this is an improvement depends entirely on what the (unstated) true user preference actually is; the exercise mainly shows how sensitive the final ranking is to weight choices on a small catalog, where a handful of songs are separated by fractions of a point.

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



