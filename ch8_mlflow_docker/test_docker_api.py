import requests

URL = "http://127.0.0.1:5001/invocations"

payload = {
    "dataframe_records": [
        {"danceability": 0.825, "energy": 0.652, "valence": 0.931, "tempo": 95.97},
        {"danceability": 0.514, "energy": 0.730, "valence": 0.334, "tempo": 171.00},
        {"danceability": 0.701, "energy": 0.425, "valence": 0.562, "tempo": 135.12},
    ]
}

if __name__ == "__main__":
    print(f"發送測試請求至 {URL} ...")
    resp = requests.post(URL, json=payload, timeout=10)
    resp.raise_for_status()
    print("✅ HTTP Status:", resp.status_code)
    print("✅ 預測曲風結果:", resp.json())
