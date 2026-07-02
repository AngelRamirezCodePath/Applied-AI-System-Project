import csv
import heapq
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass

@dataclass
class Song:
    """
    Represents a song and its attributes.
    Required by tests/test_recommender.py
    """
    id: int
    title: str
    artist: str
    genre: str
    mood: str
    energy: float
    tempo_bpm: float
    valence: float
    danceability: float
    acousticness: float

@dataclass
class UserProfile:
    """
    Represents a user's taste preferences.
    Required by tests/test_recommender.py
    """
    favorite_genre: str
    favorite_mood: str
    target_energy: float
    likes_acoustic: bool

class Recommender:
    """
    OOP implementation of the recommendation logic.
    Required by tests/test_recommender.py
    """
    def __init__(self, songs: List[Song]):
        self.songs = songs

    def recommend(self, user: UserProfile, k: int = 5) -> List[Song]:
        # TODO: Implement recommendation logic
        return self.songs[:k]

    def explain_recommendation(self, user: UserProfile, song: Song) -> str:
        # TODO: Implement explanation logic
        return "Explanation placeholder"

def load_songs(csv_path: str) -> List[Dict]:
    """Load songs from a CSV file into a list of dicts with numeric fields converted to float/int."""
    print(f"Loading songs from {csv_path}...")
    songs = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            songs.append({
                "id": int(row["id"]),
                "title": row["title"],
                "artist": row["artist"],
                "genre": row["genre"],
                "mood": row["mood"],
                "energy": float(row["energy"]),
                "tempo_bpm": float(row["tempo_bpm"]),
                "valence": float(row["valence"]),
                "danceability": float(row["danceability"]),
                "acousticness": float(row["acousticness"]),
            })
    print(f"Loaded songs: {len(songs)}")
    return songs

def score_song(user_prefs: Dict, song: Dict) -> Tuple[float, List[str]]:
    """Score a song against user preferences using the weighted Algorithm Recipe, returning (score, reasons)."""
    score = 0.0
    reasons = []

    if "genre" in user_prefs and song["genre"] == user_prefs["genre"]:
        score += 1.0  # EXPERIMENT: halved from 2.0
        reasons.append(f"matches your favorite genre ({song['genre']})")

    if "mood" in user_prefs and song["mood"] == user_prefs["mood"]:
        score += 1.5
        reasons.append(f"matches your favorite mood ({song['mood']})")

    if "energy" in user_prefs:
        energy_closeness = 1 - abs(song["energy"] - user_prefs["energy"])
        score += energy_closeness * 2.0  # EXPERIMENT: doubled from 1.0
        if energy_closeness > 0.8:
            reasons.append("has an energy level close to what you like")

    if "likes_acoustic" in user_prefs:
        if user_prefs["likes_acoustic"]:
            score += song["acousticness"] * 0.5
            if song["acousticness"] > 0.6:
                reasons.append("has an acoustic sound you tend to enjoy")
        else:
            score += (1 - song["acousticness"]) * 0.5

    return score, reasons

def recommend_songs(user_prefs: Dict, songs: List[Dict], k: int = 5) -> List[Tuple[Dict, float, str]]:
    """Score every song and return the top k (song, score, explanation) tuples, ranked highest first."""
    def judge(song):
        """Judge a single song, pairing it with its score and a human-readable explanation."""
        score, reasons = score_song(user_prefs, song)
        explanation = " and ".join(reasons) if reasons else "no strong match found"
        return (song, score, explanation)

    judged = (judge(song) for song in songs)  # generator — don't materialize all songs at once
    return heapq.nlargest(k, judged, key=lambda entry: entry[1])
