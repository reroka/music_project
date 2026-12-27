import os
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise ValueError("請設定環境變數 DATABASE_URL")

# Render PostgreSQL 有時提供 postgres:// 開頭，SQLAlchemy 2.x 需要 postgresql://
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

engine = create_engine(DATABASE_URL)

raw_spotify = pd.DataFrame([
    {"track_id": "T001", "title": "Shape of You", "artist": "Ed Sheeran", "genre": "Pop", "danceability": 0.825, "energy": 0.652, "valence": 0.931, "tempo": 95.97},
    {"track_id": "T002", "title": "Blinding Lights", "artist": "The Weeknd", "genre": "Synth-pop", "danceability": 0.514, "energy": 0.730, "valence": 0.334, "tempo": 171.00},
    {"track_id": "T003", "title": "Bad Guy", "artist": "Billie Eilish", "genre": "Electropop", "danceability": 0.701, "energy": 0.425, "valence": 0.562, "tempo": 135.12},
    {"track_id": "T004", "title": "Levitating", "artist": "Dua Lipa", "genre": "Disco-pop", "danceability": 0.702, "energy": 0.825, "valence": 0.915, "tempo": 103.01},
    {"track_id": "T005", "title": "Perfect", "artist": "Ed Sheeran", "genre": "Pop", "danceability": 0.599, "energy": 0.448, "valence": 0.168, "tempo": 95.05},
    {"track_id": "T006", "title": "Save Your Tears", "artist": "The Weeknd", "genre": "Synth-pop", "danceability": 0.680, "energy": 0.826, "valence": 0.644, "tempo": 118.05},
    {"track_id": "T007", "title": "Anti-Hero", "artist": "Taylor Swift", "genre": "Pop", "danceability": 0.637, "energy": 0.643, "valence": 0.533, "tempo": 97.00},
    {"track_id": "T008", "title": "As It Was", "artist": "Harry Styles", "genre": "Synth-pop", "danceability": 0.520, "energy": 0.731, "valence": 0.662, "tempo": 173.93},
    {"track_id": "T009", "title": "Stay", "artist": "The Kid LAROI", "genre": "Pop", "danceability": 0.591, "energy": 0.764, "valence": 0.478, "tempo": 169.92},
    {"track_id": "T010", "title": "Flowers", "artist": "Miley Cyrus", "genre": "Disco-pop", "danceability": 0.707, "energy": 0.681, "valence": 0.646, "tempo": 117.99},
    {"track_id": "T001", "title": "Shape of You", "artist": "Ed Sheeran", "genre": "Pop", "danceability": 0.825, "energy": 0.652, "valence": 0.931, "tempo": 95.97},
    {"track_id": "T999", "title": None, "artist": "Unknown", "genre": "Pop", "danceability": None, "energy": 0.5, "valence": 0.5, "tempo": 100.0},
])

raw_history = pd.DataFrame([
    {"user_id": "U1001", "track_id": "T001", "play_count": 15},
    {"user_id": "U1001", "track_id": "T004", "play_count": 8},
    {"user_id": "U1001", "track_id": "T007", "play_count": 11},
    {"user_id": "U1002", "track_id": "T002", "play_count": 22},
    {"user_id": "U1002", "track_id": "T006", "play_count": 12},
    {"user_id": "U1002", "track_id": "T008", "play_count": 9},
    {"user_id": "U1003", "track_id": "T003", "play_count": 19},
    {"user_id": "U1003", "track_id": "T005", "play_count": 7},
    {"user_id": "U1003", "track_id": "T010", "play_count": 14},
    {"user_id": "U1003", "track_id": "T001", "play_count": 0},
])

if __name__ == "__main__":
    print("開始清理資料並寫入 Render PostgreSQL...")
    clean_spotify = raw_spotify.dropna().drop_duplicates(subset=["track_id"])
    clean_history = (
        raw_history[raw_history["play_count"] > 0]
        .groupby(["user_id", "track_id"], as_index=False)["play_count"]
        .sum()
    )

    clean_spotify.to_sql("spotify_tracks", engine, if_exists="replace", index=False)
    clean_history.to_sql("user_listening_history", engine, if_exists="replace", index=False)

    print(f"✅ 成功建立 spotify_tracks (共 {len(clean_spotify)} 筆)")
    print(f"✅ 成功建立 user_listening_history (共 {len(clean_history)} 筆)")
