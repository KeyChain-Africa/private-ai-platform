FROM python:3.12-slim

WORKDIR /app

# Dépendances système requises pour compiler llama-cpp-python proprement
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    cmake \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Installation de PyTorch CPU léger avant les autres dépendances
RUN pip install --no-cache-dir torch --index-url https://pytorch.org

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
