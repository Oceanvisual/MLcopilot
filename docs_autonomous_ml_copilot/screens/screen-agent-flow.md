# Screen: Agent Flow (Архитектурная схема)

> Визуализация цикла работы агента — не UI-экран, а flow-диаграмма LangGraph StateGraph.

## Flow-диаграмма

```
┌─────────────────────────────────────────────────────────────────────┐
│                     POST /api/run-copilot                           │
│              { task: "...", dataset_path: "..." }                   │
└──────────────────────────┬──────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────────┐
│                        FastAPI Handler                              │
│   1. Создаёт initial_state                                          │
│   2. agent_app.invoke(initial_state)                               │
└──────────────────────────┬──────────────────────────────────────────┘
                           │
                           ▼ START
┌─────────────────────────────────────────────────────────────────────┐
│                       CODER NODE                                    │
│                                                                     │
│   Первый запрос:                  Запрос на исправление:            │
│   ┌──────────────────────┐        ┌──────────────────────────────┐  │
│   │ SystemMessage:       │        │ SystemMessage:               │  │
│   │  "Ты ML-Copilot..."  │        │  "Ты ML-Copilot..."          │  │
│   │ HumanMessage:        │        │ HumanMessage:                │  │
│   │  task + dataset_path │        │  предыдущий код + Traceback  │  │
│   └──────────────────────┘        └──────────────────────────────┘  │
│                                                                     │
│   GigaChat API → ответ с ```python ... ```                         │
│   extract_code() → clean_code                                       │
│   Обновляет state: current_code                                     │
└──────────────────────────┬──────────────────────────────────────────┘
                           │ (всегда)
                           ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      EXECUTOR NODE                                  │
│                                                                     │
│   current_code → tempfile.mkstemp() → temp.py                      │
│                                                                     │
│   subprocess.run([python, temp.py], timeout=30s)                    │
│                                                                     │
│   ┌──────────────┐              ┌──────────────────────────┐        │
│   │ returncode=0 │              │ returncode≠0 / timeout   │        │
│   │ success=True │              │ success=False            │        │
│   │ output=stdout│              │ output=stderr/traceback  │        │
│   └──────────────┘              └──────────────────────────┘        │
│                                                                     │
│   Обновляет state: execution_result, has_error, iterations+1        │
└──────────────────────────┬──────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────────┐
│                         ROUTER                                      │
│                    should_continue()                                │
│                                                                     │
│   has_error=True                 has_error=False                    │
│   AND iterations < 5             OR iterations >= 5                 │
│          │                               │                          │
│          ▼                               ▼                          │
│      "coder" ──────────────────────── END                          │
└──────────────────────────────────────────────────────────────────────┘
                           │ (END)
                           ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      FastAPI Response                               │
│   {                                                                 │
│     "final_code": "...",                                            │
│     "execution_result": "...",                                      │
│     "iterations": N,                                               │
│     "success": true/false                                           │
│   }                                                                 │
└─────────────────────────────────────────────────────────────────────┘
```

## Сценарии прохождения

### Успех с первого раза (итерации: 0)
```
START → CODER → EXECUTOR [success=True] → ROUTER → END
```

### Успех после исправлений (итерации: 2)
```
START → CODER → EXECUTOR [error] → ROUTER → CODER → EXECUTOR [error] → ROUTER → CODER → EXECUTOR [success] → ROUTER → END
```

### Лимит исчерпан (итерации: 5, success=false)
```
START → CODER → EXECUTOR [error] → ROUTER → ... (×5) → ROUTER → END
```

## Критические файлы

| Файл | Роль |
|---|---|
| [app/agent/graph.py](../../ml-copilot/app/agent/graph.py) | StateGraph, рёбра, router |
| [app/agent/nodes.py](../../ml-copilot/app/agent/nodes.py) | coder_node, executor_node |
| [app/agent/state.py](../../ml-copilot/app/agent/state.py) | AgentState TypedDict |
| [app/tools/executor.py](../../ml-copilot/app/tools/executor.py) | subprocess sandbox |
