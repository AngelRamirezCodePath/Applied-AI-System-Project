# 🎧 Model Card: Music Recommender Simulation

## 1. Model Name  

**VibeMatch 1.0**

---

## 2. Intended Use  

VibeMatch takes a short list of taste preferences (favorite genre, favorite mood, target energy, and whether you like acoustic sound) and suggests the 5 best-matching songs from a small fixed catalog. It generates a ranked top-5 list plus a plain-English reason for each pick, like "matches your favorite genre and has an energy level close to what you like." It assumes the user already knows and can state their own taste — it does not try to guess taste from listening history or behavior. This is a classroom exploration tool, not a product for real listeners: the catalog is only 18 songs, and the scoring rules are simple enough to read and reason about by hand, which is the whole point. It should not be treated as a realistic stand-in for a production system like Spotify.

---

## 3. How the Model Works  

Think of every song as a little profile card: what genre it is, what mood it has, how energetic it feels, and how acoustic vs. produced it sounds. A user also fills out a card saying what they like. VibeMatch compares the two cards and hands out points: a big bonus if the genres match exactly, a smaller bonus if the moods match exactly, and a sliding bonus for energy based on how *close* the song's energy is to what the user wants (being close matters, not being high or low). If the user says they like acoustic sound, acoustic songs get extra points; if not, less-acoustic songs get the extra points instead. All these bonuses just get added together into one final score — there's no fancy math, just addition. Then every song in the catalog gets scored this way, they're sorted highest to lowest, and the top 5 are returned. The starter logic only had a genre check, a mood check, and a placeholder; I filled in the actual point values, added the energy-closeness rule and the acoustic rule, and (as an experiment) tried doubling the energy bonus and halving the genre bonus to see how much the rankings would shift.

---

## 4. Data  

The catalog has 18 songs, each with 10 fields: an id, title, artist, genre, mood, energy, tempo, valence, danceability, and acousticness. There are 16 different genres across those 18 songs (only `pop` and `lofi` repeat), and the moods are similarly varied — happy, chill, intense, moody, focused, energetic, melancholic, relaxed, angry, nostalgic, euphoric, romantic, and sad each show up once or twice. I didn't add or remove any songs; this is the starter dataset as given. Because it's so small and so genre-spread-out, a lot of musical taste is missing: there's no way to tell two pop songs apart beyond one shared genre tag, whole genres (like country or metal) only have a single example, and things like lyrics, vocal style, or instrumentation aren't captured at all — only the 5 numeric/categorical fields the scoring rule actually uses.

---

## 5. Strengths  

VibeMatch works best for users whose taste is "coherent" — where genre, mood, and energy all point in a similar direction, like someone who wants happy pop at high energy, or chill lofi at low energy. In those cases the top pick is almost always the obviously "right" song, and it beats out songs that only share one trait. The energy-closeness rule in particular captures something real: it correctly rewards songs that are *near* a user's target energy rather than just "the highest energy songs win," which matches how people actually think about intensity (a fan of medium energy doesn't want the loudest song, just one at their level). The acoustic rule also behaves sensibly on its own — acoustic-loving profiles reliably surface the catalog's acoustic-heavy tracks (like *Library Rain* and *Spacewalk Thoughts*) near the top.

---

## 6. Limitations and Bias 

Where the system struggles or behaves unfairly. 

**The scoring logic creates an implicit "energy filter bubble" because genre matches are structurally rare in this catalog.** Of the 18 songs, 16 different genre tags appear, and only `pop` and `lofi` have more than one entry — so for most users, the genre bonus (worth at most 1–2 points depending on weighting) simply never fires, no matter how well it should distinguish taste. That leaves the `energy_closeness` term as the dominant, almost-always-active signal, meaning two users with wildly different genre/mood preferences but the same `target_energy` end up seeing very similar top-5 lists. I confirmed this directly in the Weight Shift experiment: doubling the energy weight let mood+energy-only matches (e.g. *Rooftop Lights*, *Spacewalk Thoughts*) overtake genre+energy matches, and for the "Nonexistent Genre/Mood" adversarial profile — where genre and mood can never match anything — the entire ranking collapsed to energy-closeness plus acousticness. This also compounds with the fact that `energy` and `acousticness` are inversely correlated in the catalog (high-energy songs are almost never acoustic and vice versa), so a user's acoustic preference doesn't add independent information — it just reinforces the same energy signal a second time, making the bubble around energy even tighter than the weights alone suggest. In practice, this means the system unintentionally favors users whose energy preference happens to align with the genre they claim to like (since real genre matches are rare, they get "outvoted" by energy for everyone else), and it has no way to break a user out of that bubble even if their stated genre and mood preferences say otherwise.

---

## 7. Evaluation  

I tested five user profiles by running `python -m src.main` and reading the top-5 list each one produced (see the full terminal output in `README.md`): three "normal" tastes — **High-Energy Pop** (`genre=pop, mood=happy, energy=0.85`), **Chill Lofi** (`genre=lofi, mood=chill, energy=0.35, likes_acoustic=True`), and **Deep Intense Rock** (`genre=rock, mood=intense, energy=0.9, likes_acoustic=False`) — plus two adversarial profiles built to try to break the scoring: **High-Energy Sad** (`genre=pop, mood=sad, energy=0.9`, a combination that doesn't really exist in real music tastes) and **Nonexistent Genre/Mood** (`genre=vaporwave, mood=ecstatic`, values that aren't in the catalog at all). For each one I checked whether the #1 song actually made sense for that "person," and whether songs further down the list still felt like reasonable, explainable picks.

**Comparing the profiles, in plain language:**

- **High-Energy Pop vs. Chill Lofi** — these two are near-opposites, and the system gets that right: the Pop fan's top pick is an upbeat, danceable, happy-sounding song (*Sunrise City*), while the Lofi fan's top picks are quiet, mellow, acoustic-leaning tracks (*Library Rain*, *Midnight Coding*). This makes sense because their `target_energy` values are almost 0.5 apart, and the Lofi fan also explicitly asked for acoustic sound, which the Pop fan's songs don't have.
- **High-Energy Pop vs. Deep Intense Rock** — both profiles want high energy (0.85 and 0.9), but they land on completely different top songs (*Sunrise City* the pop track vs. *Storm Runner* the rock track) because genre and mood still break the tie between similarly energetic songs. This is exactly what you'd want: "I like it loud and fast" isn't the same as "I like it loud, fast, *and* it's pop music."
- **Chill Lofi vs. Deep Intense Rock** — the clearest possible contrast in the whole test set, and the recommendations reflect it: quiet acoustic lo-fi tracks for one, a loud distorted rock track for the other. Nothing in their top-5 lists overlaps, which is reassuring — it means low-energy and high-energy taste genuinely produce different playlists rather than converging on generic "safe" picks.
- **High-Energy Pop vs. High-Energy Sad (adversarial)** — this is where something surprising showed up. Both profiles want `pop` at high energy, so it's no shock that *Gym Hero* and *Sunrise City* (both upbeat, high-energy pop songs) top the Sad profile's list too, genre and energy carrying the score even though "sad" never matches anything on those two songs. What *is* surprising is that *Broken Porch Light* — a slow, genuinely sad country song with energy 0.30, nothing like what this "high-energy" user asked for — still cracks the top 5 (#3) purely because its mood tag matches. In plain terms: the system doesn't notice that "I want it high-energy AND sad" is a contradictory request. It just adds up whatever partial matches it can find, so a song that's sad-but-slow sneaks in next to songs that are pop-but-happy, and the resulting list doesn't actually describe one coherent taste.
- **This is also the answer to "why does Gym Hero keep showing up for people who just want Happy Pop?"** — *Gym Hero* is tagged `pop` and `intense` (not `happy`), but it has a very high energy value (0.93). Any profile that asks for `pop` at high energy gets a big genre bonus plus a big energy-closeness bonus from *Gym Hero*, even if that profile's mood is `happy` (which Gym Hero doesn't match) or even `sad` (which it also doesn't match). Because the score is just an unweighted sum of independent bonuses, a song only needs to win on two out of three signals (here: genre + energy) to outrank songs that only win on one. That's why a workout anthem like *Gym Hero* keeps surfacing for people who technically asked for something softer and happier — the system rewards "loud and the right genre" almost as much as "actually matches everything you asked for," because it has no way to penalize the mismatched mood, only a way to reward the matched ones.
- **Nonexistent Genre/Mood** confirmed the system fails safely rather than breaking: since `vaporwave` and `ecstatic` don't exist in the catalog, those two checks simply never trigger for any song, and the recommender quietly falls back to ranking by energy closeness and acousticness alone. Nothing crashed, but the resulting list (calm, mid-energy, acoustic-leaning songs) has nothing to do with "vaporwave" — it's a coincidence that it looks reasonable, not evidence the system understood the request.

No numeric metrics were computed beyond the scores already printed by `src/main.py`; evaluation here is qualitative, based on reading and reasoning about the printed rankings and explanations.

---

## 8. Future Work  

If I kept developing this, I'd make three changes. First, I'd add `valence` into the score so the system can tell a happy-sounding song from a sad one at the same energy level — right now valence is tracked but ignored, which is exactly why a contradictory profile like "high-energy and sad" doesn't get flagged as contradictory. Second, I'd add a penalty (not just bonuses) for mismatched mood or genre, so a song like *Gym Hero* can't sneak into a "Happy Pop" list just by winning on genre and energy while quietly ignoring mood — right now the score can only go up, never down, for a mismatch. Third, I'd add a diversity rule to the ranking step, so the top 5 isn't allowed to be five near-identical high-energy songs — something like capping how many songs from the same genre or artist can appear together, so the results feel less like one repeated answer and more like a real playlist.

---

## 9. Personal Reflection  

Building this made it obvious how much a "recommendation" is really just a sum of small yes/no and closeness checks — there's no understanding of music happening, just arithmetic on labels and numbers someone typed into a spreadsheet. The most interesting discovery was from the adversarial testing: I expected a contradictory profile like "high-energy and sad" to either break the system or get an obviously bad answer, but instead it quietly produced a *plausible-looking* top 5 that was actually blending two unrelated tastes together without knowing it. That's more unsettling than an outright crash, because a real user would have no way to know the list doesn't reflect one coherent idea of what they want. It changed how I think about real recommendation apps — a smooth, confident-looking list of five songs can still be quietly wrong or incoherent underneath, and the interface gives you no sign of that.
