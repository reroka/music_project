import requests

URL = "http://127.0.0.1:3001/predict"

payload = {
    "features": {
        "danceability": 0.825,
        "energy": 0.652,
        "valence": 0.931,
        "tempo": 95.97,
    }
}

if __name__ == "__main__":
    print(f"發送測試請求至 {URL} ...")
    resp = requests.post(URL, json=payload, timeout=10)
    resp.raise_for_status()
    print("✅ HTTP Status:", resp.status_code)
    print("✅ BentoML 推論結果:", resp.json())
