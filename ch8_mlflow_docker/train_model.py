import os
import shutil
from pathlib import Path

os.environ["MLFLOW_ALLOW_FILE_STORE"] = "true"

import mlflow
import mlflow.sklearn
import numpy as np
import pandas as pd
from mlflow.models import infer_signature
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import MinMaxScaler

BASE_DIR = Path(__file__).resolve().parent
MLRUNS_DIR = BASE_DIR / "mlruns"
EXPORTED_MODEL_DIR = BASE_DIR / "exported_model"

FEATURES = ["danceability", "energy", "valence", "tempo"]

# 期中 10 首 spotify_tracks 基準資料
SEED_TRACKS = pd.DataFrame([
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
])


def generate_synthetic_dataset(seed_df: pd.DataFrame, total_samples: int = 300, random_state: int = 42) -> pd.DataFrame:
    """依據各曲風的音訊特徵分佈擴充合成訓練資料"""
    rng = np.random.default_rng(random_state)
    genres = seed_df["genre"].unique()
    samples_per_genre = total_samples // len(genres)
    rows = []

    for genre in genres:
        subset = seed_df[seed_df["genre"] == genre]
        means = subset[FEATURES].mean()
        # 若該曲風僅 1 筆資料，給予合理預設標準差
        stds = subset[FEATURES].std().fillna(
            pd.Series({"danceability": 0.05, "energy": 0.06, "valence": 0.08, "tempo": 8.0})
        )
        stds = stds.replace(0, 0.05)

        for _ in range(samples_per_genre):
            sample = {
                "danceability": float(np.clip(rng.normal(means["danceability"], stds["danceability"]), 0.0, 1.0)),
                "energy": float(np.clip(rng.normal(means["energy"], stds["energy"]), 0.0, 1.0)),
                "valence": float(np.clip(rng.normal(means["valence"], stds["valence"]), 0.0, 1.0)),
                "tempo": float(np.clip(rng.normal(means["tempo"], stds["tempo"]), 60.0, 210.0)),
                "genre": genre,
            }
            rows.append(sample)

    return pd.DataFrame(rows)


def main():
    df = generate_synthetic_dataset(SEED_TRACKS, total_samples=300, random_state=42)
    X = df[FEATURES]
    y = df["genre"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    n_estimators = 100
    max_depth = 6
    random_state = 42

    pipeline = Pipeline([
        ("scaler", MinMaxScaler()),
        ("clf", RandomForestClassifier(
            n_estimators=n_estimators,
            max_depth=max_depth,
            random_state=random_state,
        )),
    ])

    mlflow.set_tracking_uri(MLRUNS_DIR.as_uri())
    mlflow.set_experiment("music-genre-classification")

    with mlflow.start_run(run_name="rf-minmax-classifier"):
        pipeline.fit(X_train, y_train)
        y_pred = pipeline.predict(X_test)

        acc = float(accuracy_score(y_test, y_pred))
        f1 = float(f1_score(y_test, y_pred, average="weighted"))

        mlflow.log_params({
            "n_estimators": n_estimators,
            "max_depth": max_depth,
            "random_state": random_state,
            "n_samples": len(df),
            "scaler": "MinMaxScaler",
            "classifier": "RandomForestClassifier",
        })
        mlflow.log_metrics({
            "accuracy": acc,
            "f1_score": f1,
        })

        input_example = X_train.iloc[:3]
        signature = infer_signature(X_train, pipeline.predict(X_train))

        mlflow.sklearn.log_model(
            sk_model=pipeline,
            name="model",
            signature=signature,
            input_example=input_example,
            skops_trusted_types=["sklearn.tree._tree.Tree"],
        )

        if EXPORTED_MODEL_DIR.exists():
            shutil.rmtree(EXPORTED_MODEL_DIR)

        mlflow.sklearn.save_model(
            sk_model=pipeline,
            path=str(EXPORTED_MODEL_DIR),
            signature=signature,
            input_example=input_example,
            skops_trusted_types=["sklearn.tree._tree.Tree"],
        )

        print(f"✅ 訓練完成！Accuracy: {acc:.4f}, F1-Score: {f1:.4f}")
        print(f"✅ MLflow Tracking 目錄: {MLRUNS_DIR}")
        print(f"✅ 模型已匯出至: {EXPORTED_MODEL_DIR}")


if __name__ == "__main__":
    main()
