# Feature: Agent Run (POST /api/run-copilot)

## Обзор

Основная фича MVP. Принимает задачу на естественном языке и путь к датасету, запускает полный цикл LangGraph-агента (генерация → выполнение → самоисправление) и возвращает готовый скрипт с результатом.

**Статус:** ✅ Реализовано

## User Flow

```
1. Клиент отправляет POST /api/run-copilot с task + dataset_path
2. API инициализирует AgentState и вызывает agent_app.invoke(initial_state)
3. Coder Node генерирует Python-код через GigaChat
4. Executor Node запускает код в subprocess-песочнице
5. Router анализирует has_error:
   a. Ошибка И итераций < 5 → Coder Node с Traceback
   b. Успех ИЛИ лимит исчерпан → END
6. API формирует AgentResponse и возвращает клиенту
```

## API-контракт

### Request

`POST /api/run-copilot`
`Content-Type: application/json`

```json
{
  "task": "string",         // задача на естественном языке (обязательно)
  "dataset_path": "string"  // относительный путь к CSV (обязательно)
}
```

### Response (200 OK)

```json
{
  "final_code": "string",      // финальный Python-скрипт
  "execution_result": "string", // stdout или stderr последнего запуска
  "iterations": 0,              // количество итераций self-correction (0 = с первого раза)
  "success": true               // true если код выполнился без ошибок
}
```

### Ошибки

| Код | Причина |
|---|---|
| 422 | Невалидное тело запроса (нет task или dataset_path) |
| 500 | Критическая ошибка графа (GigaChat недоступен, ошибка импорта) |

## Состояния интерфейса

| Состояние | Описание |
|---|---|
| Успех с первого раза | `success: true`, `iterations: 0` |
| Успех после исправлений | `success: true`, `iterations: 1-4` |
| Лимит попыток исчерпан | `success: false`, `iterations: 5`, в `execution_result` — последний Traceback |
| Критическая ошибка | HTTP 500, `detail: "..."` |

## Модель данных

### AgentState (TypedDict, `app/agent/state.py`)

```python
messages: Annotated[list[BaseMessage], add_messages]
task: str
dataset_path: str
current_code: str
execution_result: str
has_error: bool
iterations: int
```

### Начальное состояние (инициализация в `main.py`)

```python
{
    "task": request.task,
    "dataset_path": request.dataset_path,
    "messages": [],
    "current_code": "",
    "execution_result": "",
    "has_error": False,
    "iterations": 0
}
```

## Backend-требования

- `app/agent/graph.py` — StateGraph с узлами coder, executor и условными рёбрами
- `app/agent/nodes.py` — coder_node (GigaChat), executor_node (subprocess)
- `app/agent/state.py` — AgentState TypedDict
- `app/tools/executor.py` — execute_python_code()
- Переменная окружения `GIGACHAT_CREDENTIALS` в `.env`

## Edge Cases

| Кейс | Поведение |
|---|---|
| GigaChat вернул код без ` ```python ``` ` блока | `extract_code()` возвращает сырой текст ответа |
| Код выполняется > 30 сек | subprocess.TimeoutExpired → `success: False`, сообщение о таймауте |
| Файл датасета не существует | Код агента упадёт с FileNotFoundError → Traceback уйдёт в self-correction |
| GigaChat API недоступен | Исключение в coder_node → HTTP 500 |
| Код генерирует бесконечный цикл | Таймаут 30с срабатывает, subprocess убивается |
| После 5 попыток код всё ещё падает | Возвращается `success: false` с последним Traceback |

## Тестирование

```bash
# Запустить сервер
cd ml-copilot && python main.py

# Базовый тест через curl
curl -X POST http://localhost:8000/api/run-copilot \
  -H "Content-Type: application/json" \
  -d '{"task": "Загрузи датасет и выведи первые 3 строки", "dataset_path": "app/data/credit_scoring_sample.csv"}'

# Ожидаемый результат: success: true, iterations: 0-2
```
