# Autonomous ML Copilot

Автономный AI-агент для Data Science задач. Принимает задачу на естественном языке + CSV-файл, сам пишет Python-код, запускает его в изолированной песочнице и итеративно исправляет ошибки — без участия человека.

## Стек

| Слой | Технология |
|---|---|
| Backend | Python 3.11, FastAPI, Uvicorn |
| Агент | LangGraph (StateGraph) |
| LLM | GigaChat Lite (langchain-gigachat) |
| RAG | Chroma + sentence-transformers/all-MiniLM-L6-v2 |
| Sandbox | subprocess + tempfile |
| DS-библиотеки | pandas, scikit-learn, matplotlib |
| Frontend | Next.js 14, Tailwind CSS, shadcn/ui |

## Структура

```
AutoCopilot/
├── ml-copilot/               # Backend
│   ├── main.py               # FastAPI, эндпоинты
│   ├── requirements.txt
│   ├── scripts/
│   │   └── index_docs.py     # Одноразовая индексация RAG-базы
│   └── app/
│       ├── agent/
│       │   ├── graph.py      # StateGraph (компиляция агента)
│       │   ├── nodes.py      # coder_node, executor_node
│       │   └── state.py      # AgentState TypedDict
│       ├── tools/
│       │   ├── executor.py   # subprocess sandbox
│       │   └── rag.py        # RAG retriever (Chroma)
│       └── data/             # Загруженные CSV-файлы
├── frontend/                 # Next.js UI
│   └── app/
│       ├── page.tsx          # Главная: форма запуска
│       └── result/page.tsx   # Результат: код + вывод консоли
└── docs_autonomous_ml_copilot/  # Документация проекта
```

## Быстрый старт

### Backend

```bash
# 1. Активировать venv
source .venv/bin/activate

# 2. Установить зависимости
cd ml-copilot && pip install -r requirements.txt

# 3. Создать .env
echo "GIGACHAT_CREDENTIALS=<твой_base64_токен>" > .env

# 4. Проиндексировать RAG-базу (один раз)
python scripts/index_docs.py

# 5. Запустить сервер
python main.py
# → http://localhost:8000
# → Swagger: http://localhost:8000/docs
```

### Frontend

```bash
cd frontend
npm install
npm run dev
# → http://localhost:3000
```

## API

### POST /api/run-copilot

```bash
curl -X POST http://localhost:8000/api/run-copilot \
  -H "Content-Type: application/json" \
  -d '{
    "task": "Загрузи датасет, обучи RandomForestClassifier, выведи accuracy и feature importance",
    "dataset_path": "app/data/credit_scoring_sample.csv"
  }'
```

```json
{
  "final_code": "import pandas as pd\n...",
  "execution_result": "Accuracy: 0.847\n...",
  "iterations": 1,
  "success": true
}
```

### POST /api/upload-dataset

Загрузка CSV-файла в `app/data/`. Возвращает `dataset_path` для передачи в `run-copilot`.

### GET /api/run-copilot/stream

SSE-стриминг прогресса агента в реальном времени.
События: `node_start`, `code_generated`, `execution_result`, `done`, `error`.

## Архитектура агента

```
POST /api/run-copilot
        │
        ▼
   [coder_node]  ←──────────────────┐
   GigaChat генерирует код           │
        │                            │
        ▼                            │
  [executor_node]              has_error=True
  subprocess sandbox            iterations < 10
        │                            │
        ▼                            │
     [router] ────────────────────────
        │
        │ has_error=False OR iterations >= 10
        ▼
       END → JSON-ответ
```

## Переменные окружения

`ml-copilot/.env`:
```
GIGACHAT_CREDENTIALS=<base64-токен из кабинета GigaChat>
```

## Документация

- [project-idea.md](docs_autonomous_ml_copilot/project-idea.md) — идея, архитектура, roadmap
- [backend-docs.md](docs_autonomous_ml_copilot/project/backend/backend-docs.md) — полный стек и API
- [agent-run.md](docs_autonomous_ml_copilot/features/agent-run.md) — спека главной фичи
- [rag-module.md](docs_autonomous_ml_copilot/features/rag-module.md) — RAG
- [streaming-logs.md](docs_autonomous_ml_copilot/features/streaming-logs.md) — SSE стриминг
