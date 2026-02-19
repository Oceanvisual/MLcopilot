# Feature: Стриминг логов (SSE)

## Обзор

Server-Sent Events (SSE) для передачи прогресса работы агента в реальном времени. Пользователь видит, что происходит на каждом шаге: какой узел выполняется, какой код сгенерирован, что вернул subprocess — без ожидания финального ответа.

**Статус:** ⬜ Roadmap v2

## User Flow

```
1. Клиент открывает EventSource на GET /api/run-copilot/stream?task=...&dataset_path=...
2. Сервер запускает LangGraph граф
3. По мере выполнения узлов сервер отправляет SSE-события
4. Клиент отображает их в реальном времени (логи, код, прогресс)
5. По завершении сервер отправляет event: done и закрывает соединение
```

## API-контракт

### Эндпоинт

`GET /api/run-copilot/stream`

**Query параметры:**
```
task=string           (обязательно)
dataset_path=string   (обязательно)
```

**Headers:**
```
Accept: text/event-stream
Cache-Control: no-cache
```

### SSE-события

```
event: node_start
data: {"node": "coder", "iteration": 0}

event: code_generated
data: {"code": "import pandas as pd\n...", "iteration": 0}

event: node_start
data: {"node": "executor", "iteration": 0}

event: execution_result
data: {"success": true, "output": "...", "iteration": 0}

event: node_start
data: {"node": "coder", "iteration": 1}

event: code_generated
data: {"code": "...", "iteration": 1}

event: done
data: {"final_code": "...", "execution_result": "...", "iterations": 1, "success": true}
```

## Backend-требования

- Новый эндпоинт в `main.py`: `GET /api/run-copilot/stream`
- FastAPI `StreamingResponse` с `media_type="text/event-stream"`
- LangGraph `agent_app.stream()` вместо `agent_app.invoke()` — возвращает генератор событий
- Хелпер `format_sse(event: str, data: dict) -> str` для форматирования

## Предполагаемая реализация

```python
from fastapi.responses import StreamingResponse
import json

def format_sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"

@app.get("/api/run-copilot/stream")
def run_copilot_stream(task: str, dataset_path: str):
    initial_state = { "task": task, "dataset_path": dataset_path, ... }

    def event_generator():
        for event_type, state in agent_app.stream(initial_state):
            yield format_sse("node_start", {"node": event_type})
            # ... маппинг событий LangGraph → SSE
        yield format_sse("done", {...})

    return StreamingResponse(event_generator(), media_type="text/event-stream")
```

## Frontend (EventSource, v3)

```typescript
// components/LogStream.tsx
const es = new EventSource(
  `http://localhost:8000/api/run-copilot/stream?task=${encodeURIComponent(task)}&dataset_path=${encodeURIComponent(path)}`
);

es.addEventListener('code_generated', (e) => {
  const { code, iteration } = JSON.parse(e.data);
  setCode(code);
});

es.addEventListener('done', (e) => {
  const result = JSON.parse(e.data);
  setResult(result);
  es.close();
});
```

## Edge Cases

| Кейс | Поведение |
|---|---|
| Клиент отключился в процессе | FastAPI автоматически прерывает генератор |
| GigaChat API недоступен | `event: error` с описанием → закрытие соединения |
| Таймаут subprocess | `event: execution_result` с `success: false`, затем решение роутера |
