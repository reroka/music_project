import os
import pandas as pd
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from qdrant_client import QdrantClient
from qdrant_client.models import FieldCondition, Filter, MatchValue
from sqlalchemy import create_engine, text

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
QDRANT_URL = os.getenv("QDRANT_URL")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")
COLLECTION_NAME = os.getenv("QDRANT_COLLECTION", "spotify_tracks")

if DATABASE_URL and DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

engine = create_engine(DATABASE_URL) if DATABASE_URL else None
qdrant = QdrantClient(url=QDRANT_URL, api_key=QDRANT_API_KEY) if QDRANT_URL and QDRANT_API_KEY else None

app = FastAPI(title="Chapter 7 - Render PostgreSQL + Qdrant Cloud 音樂推薦 API")


@app.get("/health")
def health_check():
    """健康檢查端點"""
    db_ok = False
    qdrant_ok = False

    if engine is not None:
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            db_ok = True
        except Exception:
            db_ok = False

    if qdrant is not None:
        try:
            qdrant_ok = qdrant.collection_exists(COLLECTION_NAME)
        except Exception:
            qdrant_ok = False

    return {
        "status": "ok" if (db_ok and qdrant_ok) else "degraded",
        "postgresql": db_ok,
        "qdrant": qdrant_ok,
        "collection": COLLECTION_NAME,
    }


@app.get("/search")
def search_music(query: str = ""):
    """音樂搜尋：支援歌名、歌手、曲風關鍵字模糊查詢"""
    if engine is None:
        raise HTTPException(status_code=500, detail="尚未設定 DATABASE_URL")

    sql = text("""
        SELECT * FROM spotify_tracks
        WHERE LOWER(title) LIKE LOWER(:q)
           OR LOWER(artist) LIKE LOWER(:q)
           OR LOWER(genre) LIKE LOWER(:q)
    """)
    with engine.connect() as conn:
        df = pd.read_sql(sql, conn, params={"q": f"%{query}%"})
    return df.to_dict(orient="records")


@app.get("/recommend/qdrant/{track_id}")
def recommend_by_qdrant(track_id: str, top_k: int = 3):
    """透過 Qdrant Cloud 執行向量相似度推薦"""
    if qdrant is None:
        raise HTTPException(status_code=500, detail="尚未設定 QDRANT_URL 或 QDRANT_API_KEY")

    matched, _ = qdrant.scroll(
        collection_name=COLLECTION_NAME,
        scroll_filter=Filter(
            must=[FieldCondition(key="track_id", match=MatchValue(value=track_id))]
        ),
        limit=1,
        with_vectors=True,
    )

    if not matched:
        raise HTTPException(status_code=404, detail=f"在 Qdrant 中找不到歌曲 ID: {track_id}")

    target_point = matched[0]
    results = qdrant.query_points(
        collection_name=COLLECTION_NAME,
        query=target_point.vector,
        limit=top_k + 1,
        with_payload=True,
    )

    recommendations = []
    for hit in results.points:
        if hit.payload.get("track_id") == track_id:
            continue
        item = dict(hit.payload)
        item["similarity_score"] = round(float(hit.score), 4)
        recommendations.append(item)
        if len(recommendations) >= top_k:
            break

    return {
        "query_track": target_point.payload,
        "recommendations": recommendations,
    }
