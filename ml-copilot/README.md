# ml-copilot — Backend

FastAPI-сервер с LangGraph-агентом. Документация проекта: [../README.md](../README.md).

## Запуск

```bash
# Из корня AutoCopilot/
source .venv/bin/activate
cd ml-copilot

pip install -r requirements.txt
python scripts/index_docs.py   # один раз — индексация RAG
python main.py                 # → http://localhost:8000
```

## Swagger UI

http://localhost:8000/docs
