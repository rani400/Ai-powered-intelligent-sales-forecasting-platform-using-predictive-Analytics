FROM python:3.12-slim
WORKDIR /opt/salesgenie
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN python -m app.ml.train
EXPOSE 8000 8501
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
