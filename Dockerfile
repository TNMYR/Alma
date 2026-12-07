FROM python:3.13-slim
WORKDIR /app

COPY backend/requirements.txt ./

RUN pip install --no-cache-dir -r requirements.txt


COPY main.py ./
COPY backend ./backend
COPY docs ./docs

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]