FROM python:3.12-slim

WORKDIR /app

COPY exported_model /app/exported_model

RUN pip install --no-cache-dir -r /app/exported_model/requirements.txt

EXPOSE 5001

CMD ["mlflow", "models", "serve", "-m", "/app/exported_model", "-h", "0.0.0.0", "-p", "5001", "--no-conda"]
