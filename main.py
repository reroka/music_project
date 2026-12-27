import os
from fastapi import FastAPI, HTTPException
from sqlalchemy import create_engine, text
import pandas as pd
from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics.pairwise import cosine_similarity

app = FastAPI(title="Chapter 5 - 音樂搜尋與推薦系統 API")
DB_URL = os.getenv("DATABASE_URL", "postgresql://user:password@host:5432/dbname?sslmode=require")
engine = create_engine(DB_URL)

@app.get("/search")
def search_music(query: str = ""):
    """音樂搜尋演算法：支援歌名、歌手、曲風關鍵字模糊查詢"""
    sql = text("""
        SELECT * FROM spotify_tracks 
        WHERE LOWER(title) LIKE LOWER(:q) 
           OR LOWER(artist) LIKE LOWER(:q) 
           OR LOWER(genre) LIKE LOWER(:q)
    """)
    with engine.connect() as conn:
        df = pd.read_sql(sql, conn, params={"q": f"%{query}%"})
    return df.to_dict(orient="records")

@app.get("/recommend/track/{track_id}")
def recommend_by_track(track_id: str, top_k: int = 3):
    """基於內容之推薦演算法 (Content-Based)：計算 Spotify 音訊特徵餘弦相似度"""
    with engine.connect() as conn:
        df = pd.read_sql("SELECT * FROM spotify_tracks", conn)
    
    if track_id not in df["track_id"].values:
        raise HTTPException(status_code=404, detail="找不到該歌曲 ID")
    
    features = ["danceability", "energy", "valence", "tempo"]
    scaler = MinMaxScaler()
    scaled_features = scaler.fit_transform(df[features])
    sim_matrix = cosine_similarity(scaled_features)
    
    idx = df.index[df["track_id"] == track_id][0]
    sim_scores = list(enumerate(sim_matrix[idx]))
    sim_scores = sorted(sim_scores, key=lambda x: x[1], reverse=True)
    
    rec_indices = [i[0] for i in sim_scores if i[0] != idx][:top_k]
    result = df.iloc[rec_indices].copy()
    result["similarity_score"] = [round(float(sim_matrix[idx][i]), 4) for i in rec_indices]
    return result.to_dict(orient="records")

@app.get("/recommend/user/{user_id}")
def recommend_for_user(user_id: str, top_k: int = 3):
    """個人化推薦：結合 MSD 使用者聆聽紀錄與 Spotify 音樂特徵進行推薦"""
    with engine.connect() as conn:
        tracks_df = pd.read_sql("SELECT * FROM spotify_tracks", conn)
        hist_df = pd.read_sql(
            text("SELECT * FROM user_listening_history WHERE user_id = :uid"),
            conn, params={"uid": user_id}
        )
    if hist_df.empty:
        raise HTTPException(status_code=404, detail="找不到該使用者的聆聽紀錄")
    
    # 找出使用者最常聽的歌曲作為推薦基準
    fav_track_id = hist_df.sort_values(by="play_count", ascending=False).iloc[0]["track_id"]
    recs = recommend_by_track(fav_track_id, top_k=len(tracks_df))
    
    # 過濾掉使用者已經聽過的歌
    listened_ids = set(hist_df["track_id"].values)
    unheard_recs = [r for r in recs if r["track_id"] not in listened_ids][:top_k]
    return {"favorite_track_id": fav_track_id, "recommendations": unheard_recs}

@app.get("/history/{user_id}")
def get_user_history(user_id: str):
    """查詢 Million Song Dataset 使用者聆聽紀錄 (JOIN Spotify 資料表)"""
    sql = text("""
        SELECT h.user_id, s.track_id, s.title, s.artist, s.genre, h.play_count
        FROM user_listening_history h
        JOIN spotify_tracks s ON h.track_id = s.track_id
        WHERE h.user_id = :uid
        ORDER BY h.play_count DESC
    """)
    with engine.connect() as conn:
        df = pd.read_sql(sql, conn, params={"uid": user_id})
    return df.to_dict(orient="records")
