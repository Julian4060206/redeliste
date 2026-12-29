FROM python:3.12.12-slim
WORKDIR /app
# Abhängigkeiten separat installieren, damit reine Codeänderungen den Build-Cache nutzen.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "5005", "--no-access-log", "--log-level", "warning"]
