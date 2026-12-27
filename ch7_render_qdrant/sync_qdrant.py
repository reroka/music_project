import os
import pandas as pd
from dotenv import load_dotenv
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams
from sklearn.preprocessing import MinMaxScaler
from sqlalchemy import create_engine

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
QDRANT_URL = os.getenv("QDRANT_URL")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")
COLLECTION_NAME = os.getenv("QDRANT_COLLECTION", "spotify_tracks")

if not DATABASE_URL or not QDRANT_URL or not QDRANT_API_KEY:
    raise ValueError("請確認環境變數 DATABASE_URL、QDRANT_URL 與 QDRANT_API_KEY 皆已設定")

if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

engine = create_engine(DATABASE_URL)
qdrant = QdrantClient(url=QDRANT_URL, api_key=QDRANT_API_KEY)


def main():
    print("從 PostgreSQL 讀取 spotify_tracks...")
    with engine.connect() as conn:
        df = pd.read_sql("SELECT * FROM spotify_tracks ORDER BY track_id", conn)

    if df.empty:
        raise RuntimeError("spotify_tracks 資料表為空，請先執行 init_db.py")

    features = ["danceability", "energy", "valence", "tempo"]
    scaler = MinMaxScaler()
    vectors = scaler.fit_transform(df[features]).tolist()

    if qdrant.collection_exists(COLLECTION_NAME):
        qdrant.delete_collection(COLLECTION_NAME)

    qdrant.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=VectorParams(size=len(features), distance=Distance.COSINE),
    )

    points = []
    for idx, row in df.iterrows():
        points.append(
            PointStruct(
                id=idx + 1,
                vector=vectors[idx],
                payload={
                    "track_id": row["track_id"],
                    "title": row["title"],
                    "artist": row["artist"],
                    "genre": row["genre"],
                    "danceability": float(row["danceability"]),
                    "energy": float(row["energy"]),
                    "valence": float(row["valence"]),
                    "tempo": float(row["tempo"]),
                },
            )
        )

    qdrant.upsert(collection_name=COLLECTION_NAME, points=points)
    print(f"✅ 成功同步 {len(points)} 筆音樂向量至 Qdrant Cloud Collection '{COLLECTION_NAME}'")


if __name__ == "__main__":
    main()
