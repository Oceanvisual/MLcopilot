# Feature: RAG-модуль (Knowledge Base)

## Обзор

Векторная база знаний для обогащения контекста Coder Node перед генерацией кода. Агент перед написанием скрипта сначала делает поиск по документации релевантных библиотек и получает точные API-примеры — снижает количество ошибок и итераций self-correction.

**Статус:** ⬜ Roadmap v2 (`app/tools/rag.py` — пустой заглушка)

## User Flow

```
1. Coder Node получает задачу
2. RAG Retriever делает similarity search по базе знаний
3. Находит релевантные фрагменты документации (например, sklearn.ensemble.RandomForestClassifier)
4. Фрагменты добавляются в системный промпт GigaChat
5. GigaChat генерирует код с точными сигнатурами функций → меньше ошибок
```

## Архитектурные решения

**Векторный store:** Chroma (локальный, без сервера) или FAISS — оба легковесные, без Docker.

**Эмбеддинг-модель:** `sentence-transformers/all-MiniLM-L6-v2` (работает локально, ~80MB).

**Источники документации:**
- pandas (read_csv, DataFrame, groupby, merge...)
- scikit-learn (fit, predict, Pipeline, метрики...)
- matplotlib (pyplot, savefig...)
- pytorch (опционально, для нейросетей)

## API-контракт

RAG не добавляет новый HTTP-эндпоинт — это внутренний инструмент Coder Node. POST `/api/run-copilot` остаётся неизменным.

## Модель данных

### Документ в векторной базе

```python
{
    "id": "sklearn_random_forest_001",
    "content": "RandomForestClassifier(n_estimators=100, ...) — пример использования: ...",
    "metadata": {
        "library": "scikit-learn",
        "category": "ensemble",
        "function": "RandomForestClassifier"
    }
}
```

## Backend-требования

- `app/tools/rag.py` — реализовать `get_relevant_docs(query: str) -> str`
- Интегрировать вызов в `coder_node` (`app/agent/nodes.py`) — добавить RAG-контекст в системный промпт
- Скрипт индексации документации (одноразовый запуск)
- Зависимости: `langchain-community`, `chromadb` или `faiss-cpu`, `sentence-transformers`

## Предполагаемая реализация (rag.py)

```python
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings

embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
vectorstore = Chroma(persist_directory="./chroma_db", embedding_function=embeddings)

def get_relevant_docs(query: str, k: int = 3) -> str:
    docs = vectorstore.similarity_search(query, k=k)
    return "\n\n".join([d.page_content for d in docs])
```

## Edge Cases

| Кейс | Поведение |
|---|---|
| База знаний пустая / не проиндексирована | Fallback: Coder Node работает без RAG-контекста |
| Запрос не нашёл релевантных документов | Возвращается пустая строка, промпт не изменяется |
| Модель эмбеддингов не загружена | Graceful degradation — RAG отключается, логируется warning |
