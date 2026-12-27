import os
import pathlib

# 💡 如果你有去申請 Neon 免費 PostgreSQL，請設定環境變數 DATABASE_URL！
# 沒換的話預設會使用佔位符連線字串！
DB_URL = os.getenv("DATABASE_URL", "postgresql://user:password@host:5432/dbname?sslmode=require")

# 1. 產生 Chapter 4：建立資料庫與處理 Million Song Dataset / Spotify 資料表
init_db_code = f'''import pandas as pd
from sqlalchemy import create_engine

DB_URL = "{DB_URL}"
engine = create_engine(DB_URL)

# 模擬原始 Spotify 資料集 (含缺失值與重複值，展示 Ch4 資料清理過程)
raw_spotify = pd.DataFrame([
    {{"track_id": "T001", "title": "Shape of You", "artist": "Ed Sheeran", "genre": "Pop", "danceability": 0.825, "energy": 0.652, "valence": 0.931, "tempo": 95.97}},
    {{"track_id": "T002", "title": "Blinding Lights", "artist": "The Weeknd", "genre": "Synth-pop", "danceability": 0.514, "energy": 0.730, "valence": 0.334, "tempo": 171.00}},
    {{"track_id": "T003", "title": "Bad Guy", "artist": "Billie Eilish", "genre": "Electropop", "danceability": 0.701, "energy": 0.425, "valence": 0.562, "tempo": 135.12}},
    {{"track_id": "T004", "title": "Levitating", "artist": "Dua Lipa", "genre": "Disco-pop", "danceability": 0.702, "energy": 0.825, "valence": 0.915, "tempo": 103.01}},
    {{"track_id": "T005", "title": "Perfect", "artist": "Ed Sheeran", "genre": "Pop", "danceability": 0.599, "energy": 0.448, "valence": 0.168, "tempo": 95.05}},
    {{"track_id": "T006", "title": "Save Your Tears", "artist": "The Weeknd", "genre": "Synth-pop", "danceability": 0.680, "energy": 0.826, "valence": 0.644, "tempo": 118.05}},
    {{"track_id": "T007", "title": "Anti-Hero", "artist": "Taylor Swift", "genre": "Pop", "danceability": 0.637, "energy": 0.643, "valence": 0.533, "tempo": 97.00}},
    {{"track_id": "T008", "title": "As It Was", "artist": "Harry Styles", "genre": "Synth-pop", "danceability": 0.520, "energy": 0.731, "valence": 0.662, "tempo": 173.93}},
    {{"track_id": "T009", "title": "Stay", "artist": "The Kid LAROI", "genre": "Pop", "danceability": 0.591, "energy": 0.764, "valence": 0.478, "tempo": 169.92}},
    {{"track_id": "T010", "title": "Flowers", "artist": "Miley Cyrus", "genre": "Disco-pop", "danceability": 0.707, "energy": 0.681, "valence": 0.646, "tempo": 117.99}},
    {{"track_id": "T001", "title": "Shape of You", "artist": "Ed Sheeran", "genre": "Pop", "danceability": 0.825, "energy": 0.652, "valence": 0.931, "tempo": 95.97}}, # 重複資料
    {{"track_id": "T999", "title": None, "artist": "Unknown", "genre": "Pop", "danceability": None, "energy": 0.5, "valence": 0.5, "tempo": 100.0}}, # 缺失資料
])

# 模擬 Million Song Dataset 使用者歌曲聆聽紀錄
raw_history = pd.DataFrame([
    {{"user_id": "U1001", "track_id": "T001", "play_count": 15}},
    {{"user_id": "U1001", "track_id": "T004", "play_count": 8}},
    {{"user_id": "U1001", "track_id": "T007", "play_count": 11}},
    {{"user_id": "U1002", "track_id": "T002", "play_count": 22}},
    {{"user_id": "U1002", "track_id": "T006", "play_count": 12}},
    {{"user_id": "U1002", "track_id": "T008", "play_count": 9}},
    {{"user_id": "U1003", "track_id": "T003", "play_count": 19}},
    {{"user_id": "U1003", "track_id": "T005", "play_count": 7}},
    {{"user_id": "U1003", "track_id": "T010", "play_count": 14}},
    {{"user_id": "U1003", "track_id": "T001", "play_count": 0}}, # 無效播放次數
])

if __name__ == "__main__":
    print("開始執行 Chapter 4 資料清理與資料庫建置...")
    # 處理 Spotify 音樂資料表：去除缺失值與重複的 track_id
    clean_spotify = raw_spotify.dropna().drop_duplicates(subset=["track_id"])
    
    # 處理使用者聆聽紀錄：過濾掉播放次數 <= 0 的異常紀錄，並彙整同一使用者的聆聽次數
    clean_history = raw_history[raw_history["play_count"] > 0].groupby(["user_id", "track_id"], as_index=False)["play_count"].sum()
    
    # 寫入資料庫
    clean_spotify.to_sql("spotify_tracks", engine, if_exists="replace", index=False)
    clean_history.to_sql("user_listening_history", engine, if_exists="replace", index=False)
    print(f"✅ 成功建立 spotify_tracks 資料表 (共 {{len(clean_spotify)}} 筆有效歌曲)")
    print(f"✅ 成功建立 user_listening_history 資料表 (共 {{len(clean_history)}} 筆有效聆聽紀錄)")
'''

# 2. 產生 Chapter 5：以 FastAPI 實作音樂搜尋和推薦演算法
main_code = f'''from fastapi import FastAPI, HTTPException
from sqlalchemy import create_engine, text
import pandas as pd
from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics.pairwise import cosine_similarity

app = FastAPI(title="Chapter 5 - 音樂搜尋與推薦系統 API")
DB_URL = "{DB_URL}"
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
        df = pd.read_sql(sql, conn, params={{"q": f"%{{query}}%"}})
    return df.to_dict(orient="records")

@app.get("/recommend/track/{{track_id}}")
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

@app.get("/recommend/user/{{user_id}}")
def recommend_for_user(user_id: str, top_k: int = 3):
    """個人化推薦：結合 MSD 使用者聆聽紀錄與 Spotify 音樂特徵進行推薦"""
    with engine.connect() as conn:
        tracks_df = pd.read_sql("SELECT * FROM spotify_tracks", conn)
        hist_df = pd.read_sql(
            text("SELECT * FROM user_listening_history WHERE user_id = :uid"),
            conn, params={{"uid": user_id}}
        )
    if hist_df.empty:
        raise HTTPException(status_code=404, detail="找不到該使用者的聆聽紀錄")
    
    # 找出使用者最常聽的歌曲作為推薦基準
    fav_track_id = hist_df.sort_values(by="play_count", ascending=False).iloc[0]["track_id"]
    recs = recommend_by_track(fav_track_id, top_k=len(tracks_df))
    
    # 過濾掉使用者已經聽過的歌
    listened_ids = set(hist_df["track_id"].values)
    unheard_recs = [r for r in recs if r["track_id"] not in listened_ids][:top_k]
    return {{"favorite_track_id": fav_track_id, "recommendations": unheard_recs}}

@app.get("/history/{{user_id}}")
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
        df = pd.read_sql(sql, conn, params={{"uid": user_id}})
    return df.to_dict(orient="records")
'''

# 3. 產生 Chapter 6：以 Streamlit 建立使用者介面
app_code = '''import streamlit as st
import requests
import pandas as pd

API_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="音樂搜尋與推薦系統", layout="wide")
st.title("🎵 期中專題：音樂搜尋與推薦系統 (Ch4 ~ Ch6 實作展示)")

tab1, tab2, tab3 = st.tabs([
    "📁 Ch4: 資料庫與聆聽紀錄查詢", 
    "🔍 Ch5-1: FastAPI 音樂搜尋", 
    "✨ Ch5-2 & Ch6: 智慧音樂推薦介面"
])

with tab1:
    st.subheader("1. Spotify 音樂資料表 (`spotify_tracks`)")
    try:
        all_tracks = requests.get(f"{API_URL}/search").json()
        st.dataframe(pd.DataFrame(all_tracks), use_container_width=True)
    except Exception:
        st.error("⚠️ 請先啟動 FastAPI 後端伺服器 (uv run uvicorn main:app --reload)")

    st.subheader("2. Million Song Dataset 使用者歌曲聆聽紀錄 (`user_listening_history`)")
    uid = st.selectbox("選擇使用者 ID 查看聆聽紀錄：", ["U1001", "U1002", "U1003"])
    if st.button("載入聆聽紀錄", type="primary"):
        res = requests.get(f"{API_URL}/history/{uid}")
        if res.status_code == 200:
            st.dataframe(pd.DataFrame(res.json()), use_container_width=True)

with tab2:
    st.subheader("透過 FastAPI `/search` 端點搜尋音樂")
    query = st.text_input("輸入歌名、歌手或曲風關鍵字（例如：Pop, Ed Sheeran, Weeknd）：", "")
    if st.button("執行搜尋", type="primary"):
        res = requests.get(f"{API_URL}/search", params={"query": query})
        if res.status_code == 200 and res.json():
            st.success(f"共找到 {len(res.json())} 首符合的歌曲：")
            st.dataframe(pd.DataFrame(res.json()), use_container_width=True)
        else:
            st.warning("查無符合條件的歌曲。")

with tab3:
    st.subheader("演算法一：以單曲音訊特徵推薦相似歌曲")
    try:
        all_tracks = requests.get(f"{API_URL}/search").json()
        track_options = {f"{t['track_id']} - {t['title']} ({t['artist']})": t['track_id'] for t in all_tracks}
        selected_label = st.selectbox("選擇一首基準歌曲：", list(track_options.keys()))
        if st.button("計算餘弦相似度並推薦", type="primary"):
            tid = track_options[selected_label]
            res = requests.get(f"{API_URL}/recommend/track/{tid}")
            if res.status_code == 200:
                st.dataframe(pd.DataFrame(res.json()), use_container_width=True)
    except Exception:
        st.warning("等待後端連線中...")

    st.divider()
    st.subheader("演算法二：結合 MSD 聆聽紀錄之個人化推薦")
    rec_uid = st.selectbox("選擇要進行個人化推薦的使用者：", ["U1001", "U1002", "U1003"], key="rec_user")
    if st.button("產生個人化未聽過歌單", type="primary"):
        res = requests.get(f"{API_URL}/recommend/user/{rec_uid}")
        if res.status_code == 200:
            data = res.json()
            st.info(f"系統分析該使用者最常聆聽的歌曲 ID 為：{data['favorite_track_id']}，以下為推薦的新歌：")
            st.dataframe(pd.DataFrame(data["recommendations"]), use_container_width=True)
'''

pathlib.Path("init_db.py").write_text(init_db_code, encoding="utf-8")
pathlib.Path("main.py").write_text(main_code, encoding="utf-8")
pathlib.Path("app.py").write_text(app_code, encoding="utf-8")
print("🎉 完美！init_db.py、main.py、app.py 三個檔案已經自動建立完成！")