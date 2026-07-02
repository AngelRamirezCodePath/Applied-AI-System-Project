"""
Command line runner for the Music Recommender Simulation.

This file helps you quickly run and test your recommender.

You will implement the functions in recommender.py:
- load_songs
- score_song
- recommend_songs
"""

from src.recommender import load_songs, recommend_songs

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


def main() -> None:
    songs = load_songs("data/songs.csv")

    for profile_name, user_prefs in USER_PROFILES.items():
        recommendations = recommend_songs(user_prefs, songs, k=5)

        print("\n" + "=" * 50)
        print(f"PROFILE: {profile_name}  {user_prefs}")
        print("TOP RECOMMENDATIONS")
        print("=" * 50)
        for rank, (song, score, explanation) in enumerate(recommendations, start=1):
            print(f"\n{rank}. {song['title']} (Score: {score:.2f})")
            print(f"   Reasons: {explanation}")
        print()


if __name__ == "__main__":
    main()
