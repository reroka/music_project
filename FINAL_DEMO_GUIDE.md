# 期末專題展示指南 (FINAL_DEMO_GUIDE)

本指南將 **Q1（Chapter 7）**、**Q2（Chapter 8）**、**Q3（Chapter 9）** 分成三個獨立區塊，方便助教逐項檢查。

---

## Q1（Chapter 7）：Render PostgreSQL + FastAPI & Qdrant Cloud
**資料夾位置**：`ch7_render_qdrant/`

### 1. 環境變數設定
複製 `.env.example` 為 `.env` 並填入 Render PostgreSQL 與 Qdrant Cloud 連線資訊：
```powershell
cd ch7_render_qdrant
copy .env.example .env
```

### 2. 初始化資料庫與同步向量至 Qdrant Cloud
```powershell
uv venv --python 3.12
uv pip install -r requirements.txt
.\.venv\Scripts\python.exe init_db.py
.\.venv\Scripts\python.exe sync_qdrant.py
```

### 3. 本機啟動 FastAPI 展示（或部署至 Render）
```powershell
.\.venv\Scripts\uvicorn.exe main:app --host 0.0.0.0 --port 8000
```
- **Swagger UI**：`http://127.0.0.1:8000/docs`
- **健康檢查**：`http://127.0.0.1:8000/health`
- **搜尋音樂**：`http://127.0.0.1:8000/search?query=Pop`
- **Qdrant 向量推薦**：`http://127.0.0.1:8000/recommend/qdrant/T001`
- **Render 部署設定**：已附 `render.yaml`（啟動指令 `uvicorn main:app --host 0.0.0.0 --port $PORT`）。

---

## Q2（Chapter 8）：MLflow Tracking & Signature + Docker 部署
**資料夾位置**：`ch8_mlflow_docker/`

### 1. 訓練模型並記錄至 MLflow
```powershell
cd ch8_mlflow_docker
.\.venv\Scripts\python.exe train_model.py
```

### 2. 開啟 MLflow UI 給助教檢查
```powershell
cd ch8_mlflow_docker
$env:MLFLOW_ALLOW_FILE_STORE="true"
.\.venv\Scripts\mlflow.exe ui --backend-store-uri .\mlruns --port 5000
```
- **MLflow UI 網址**：`http://127.0.0.1:5000`

### 3. Docker 建置、啟動與 API 測試
```powershell
cd ch8_mlflow_docker
docker build -t music-genre-mlflow:latest .
docker run -d --name music-mlflow-api -p 5001:5001 music-genre-mlflow:latest
.\.venv\Scripts\python.exe test_docker_api.py
```
- **推論端點**：`POST http://127.0.0.1:5001/invocations`

---

## Q3（Chapter 9）：BentoML 模型服務部署
**資料夾位置**：`ch9_bentoml/`

### 1. 匯入 Ch8 訓練完成的模型至 BentoML Model Store
```powershell
cd ch9_bentoml
.\.venv\Scripts\python.exe import_model.py
```

### 2. 啟動 BentoML 服務
> 註：若本機 3000 port 已被其他服務（例如 Gitea）佔用，請改用 `--port 3001`。
```powershell
cd ch9_bentoml
.\.venv\Scripts\bentoml.exe serve service:MusicGenreService --port 3001
```
- **Swagger UI**：`http://127.0.0.1:3001`
- **推論端點**：`POST http://127.0.0.1:3001/predict`

### 3. 驗證 BentoML API
```powershell
cd ch9_bentoml
.\.venv\Scripts\python.exe test_bentoml_api.py
```
