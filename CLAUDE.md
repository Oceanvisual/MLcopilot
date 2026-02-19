# Autonomous ML Copilot

Автономный LangGraph-агент, который принимает задачу на естественном языке + путь к CSV, генерирует Python-код через GigaChat, выполняет его в subprocess-песочнице и итеративно исправляет ошибки (self-correction loop, до 10 попыток).

## Структура репозитория

```
AutoCopilot/
├── ml-copilot/           # Backend (FastAPI + LangGraph)
│   ├── main.py           # FastAPI app, эндпоинты
│   ├── requirements.txt
│   └── app/
│       ├── agent/
│       │   ├── graph.py  # StateGraph
│       │   ├── nodes.py  # coder_node, executor_node
│       │   └── state.py  # AgentState TypedDict
│       └── tools/
│           ├── executor.py  # subprocess sandbox
│           └── rag.py       # RAG (заглушка, v2)
└── docs_autonomous_ml_copilot/  # Документация
```

## Dev-команды

```bash
# Из корня AutoCopilot/
source .venv/bin/activate
cd ml-copilot

# Установить зависимости
pip install -r requirements.txt

# Запустить сервер (порт 8000, reload)
python main.py
# → http://localhost:8000
# → Swagger: http://localhost:8000/docs
```

## Стек

**Backend (реализован):** Python 3.11, FastAPI, Uvicorn, LangGraph, langchain-gigachat, Pydantic v2

**Frontend (TBD v3):** Next.js 14 App Router, Tailwind CSS, shadcn/ui, порт 3000

## Переменные окружения

`ml-copilot/.env`:
```
GIGACHAT_CREDENTIALS=<base64-токен>
```

## Правила кодирования

- Python 3.11 — **не 3.14** (несовместимость pydantic v1 в gigachat SDK)
- `AgentState` — TypedDict, ключи: `messages`, `task`, `dataset_path`, `rag_context`, `current_code`, `execution_result`, `has_error`, `iterations`
- Новые узлы LangGraph: добавлять в `graph.py` через `workflow.add_node()`
- Sandbox всегда через `execute_python_code()` из `app/tools/executor.py` — не eval/exec напрямую
- Системный промпт для LLM — только на русском языке
- GigaChat модель: `"GigaChat"` (Lite), `verify_ssl_certs=False`

## Документация

- @docs_autonomous_ml_copilot/project-idea.md — идея, архитектура, roadmap
- @docs_autonomous_ml_copilot/project/backend/backend-docs.md — полный стек и API
- @docs_autonomous_ml_copilot/features/agent-run.md — спека главной фичи
- @docs_autonomous_ml_copilot/features/rag-module.md — RAG (v2)
- @docs_autonomous_ml_copilot/features/streaming-logs.md — SSE стриминг (v2)
- @docs_autonomous_ml_copilot/screens/screen-agent-flow.md — flow-диаграмма агента
