# Backend: Autonomous ML Copilot

## Стек

| Слой | Технология |
|---|---|
| HTTP-сервер | FastAPI + Uvicorn |
| Валидация | Pydantic v2 |
| Оркестрация агента | LangGraph (StateGraph) |
| LLM | GigaChat Lite (langchain-gigachat) |
| LLM-интеграция | LangChain Core |
| Песочница | Python subprocess + tempfile |
| Data Science | pandas, scikit-learn, matplotlib |
| Python | 3.11 (не 3.14 — несовместимость pydantic v1) |

## Структура проекта

```
AutoCopilot/
├── ml-copilot/
│   ├── main.py                        # FastAPI app + эндпоинты
│   ├── requirements.txt
│   └── app/
│       ├── agent/
│       │   ├── graph.py               # StateGraph (компиляция агента)
│       │   ├── nodes.py               # coder_node, executor_node
│       │   └── state.py               # AgentState (TypedDict)
│       └── tools/
│           ├── executor.py            # execute_python_code() — subprocess sandbox
│           └── rag.py                 # RAG-модуль (заглушка, v2)
├── docs_autonomous_ml_copilot/        # Документация
└── .venv/                             # Python 3.11 venv
```

## Переменные окружения

Файл `.env` в `/Users/Misha/Desktop/AutoCopilot/ml-copilot/`:

```env
GIGACHAT_CREDENTIALS=<base64-токен из кабинета GigaChat>
```

## Dev-команды

```bash
# Активировать venv (из корня AutoCopilot/)
source .venv/bin/activate

# Установить зависимости
cd ml-copilot && pip install -r requirements.txt

# Запустить сервер
python main.py
# → http://0.0.0.0:8000 (reload=True)
# → Swagger UI: http://localhost:8000/docs
```

## API-эндпоинты

### POST /api/run-copilot

Запускает полный цикл агента.

**Request:**
```json
{
  "task": "Загрузи датасет, выведи первые 5 строк и базовую статистику",
  "dataset_path": "app/data/credit_scoring_sample.csv"
}
```

**Response:**
```json
{
  "final_code": "import pandas as pd\ndf = pd.read_csv(...)",
  "execution_result": "   age  income ...",
  "iterations": 1,
  "success": true
}
```

**HTTP 500** — критическая ошибка графа (не ошибка кода агента).
**HTTP 422** — невалидное тело запроса (оба поля обязательны).

## Архитектура LangGraph

```
START → [coder_node] → [executor_node] → router()
                              ↑                |
                              └── has_error ───┘
                                  iterations < MAX_RETRIES
```

### AgentState (TypedDict)
```python
messages: Annotated[list[BaseMessage], add_messages]  # история диалога (LangGraph convention)
task: str                   # задача на естественном языке
dataset_path: str           # путь к CSV-файлу
rag_context: str            # RAG-результат, кешируется после первой итерации
current_code: str           # последний сгенерированный код
execution_result: str       # stdout / stderr из subprocess
has_error: bool             # флаг ошибки выполнения
iterations: int             # счётчик попыток исправления
```

### coder_node
1. Если `has_error == False` — первый промпт: задача + путь к файлу
2. Если `has_error == True` — промпт: задача + путь + предыдущий код + Traceback (полный контекст)
3. RAG-контекст вычисляется один раз и кешируется в `rag_context`, при повторных итерациях берётся из state
4. Извлекает код из ответа GigaChat регуляркой: ` ```python ... ``` `

### executor_node
1. Записывает код в `tempfile.mkstemp(suffix=".py")`
2. `Popen([sys.executable, temp_file]) + proc.communicate(timeout=30)` — при таймауте явный `proc.kill()`
3. Возвращает `{"success": True/False, "output": stdout/stderr}`

### router (should_continue)
```
has_error AND iterations < MAX_RETRIES  →  "coder"
NOT has_error                           →  END
iterations >= MAX_RETRIES               →  END
```
`MAX_RETRIES = 10`

## Sandbox: ограничения и безопасность

- Таймаут: 30 секунд (защита от бесконечных циклов) — процесс явно убивается через `proc.kill()`
- Изоляция: subprocess (отдельный процесс, не eval/exec)
- `sys.executable` — гарантирует запуск в текущем venv с нужными библиотеками
- Нет сетевых ограничений — агент может импортировать любые установленные пакеты

## Аппаратные ограничения

MacBook M1 8 ГБ Unified Memory. Принятые решения:
- LLM в облаке (GigaChat API), не локально
- Нет Docker
- subprocess вместо тяжёлых sandbox-контейнеров
- Все DS-операции (pandas/sklearn) выполняются в subprocess
