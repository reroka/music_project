import bentoml
import pandas as pd
from pydantic import BaseModel, Field


class TrackFeatures(BaseModel):
    danceability: float = Field(0.825, ge=0.0, le=1.0, description="舞曲適合度 (0~1)")
    energy: float = Field(0.652, ge=0.0, le=1.0, description="能量強度 (0~1)")
    valence: float = Field(0.931, ge=0.0, le=1.0, description="情緒正向度 (0~1)")
    tempo: float = Field(95.97, ge=40.0, le=240.0, description="節奏速度 (BPM)")


@bentoml.service(
    name="music_genre_service",
    traffic={"timeout": 30},
)
class MusicGenreService:
    def __init__(self) -> None:
        self.model = bentoml.mlflow.load_model("music_genre_classifier:latest")

    @bentoml.api
    def predict(self, features: TrackFeatures) -> dict:
        """輸入音訊特徵，回傳預測曲風與各類別機率"""
        df = pd.DataFrame([features.model_dump()])
        predicted_genre = str(self.model.predict(df)[0])

        probabilities = {}
        if hasattr(self.model, "predict_proba"):
            probs = self.model.predict_proba(df)[0]
            classes = self.model.classes_
            probabilities = {str(cls): round(float(p), 4) for cls, p in zip(classes, probs)}

        return {
            "predicted_genre": predicted_genre,
            "probabilities": probabilities,
        }
