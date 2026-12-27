import streamlit as st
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
