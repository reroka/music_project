from pathlib import Path
import bentoml

BASE_DIR = Path(__file__).resolve().parent
EXPORTED_MODEL_DIR = (BASE_DIR / ".." / "ch8_mlflow_docker" / "exported_model").resolve()


def main():
    if not EXPORTED_MODEL_DIR.exists():
        raise FileNotFoundError(
            f"找不到 Ch8 匯出的模型目錄: {EXPORTED_MODEL_DIR}，請先執行 ch8_mlflow_docker/train_model.py"
        )

    bento_model = bentoml.mlflow.import_model(
        name="music_genre_classifier",
        model_uri=str(EXPORTED_MODEL_DIR),
    )
    print(f"✅ 成功匯入模型至 BentoML Model Store: {bento_model.tag}")


if __name__ == "__main__":
    main()
