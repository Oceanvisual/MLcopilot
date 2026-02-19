from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import uvicorn
import json
import shutil
from pathlib import Path

from app.agent.graph import agent_app

app = FastAPI(
    title="Autonomous ML Copilot API",
    description="API для запуска AI-агента, который пишет и выполняет Python-код для анализа данных.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Абсолютный путь — не зависит от CWD в момент запуска сервера
UPLOAD_DIR = Path(__file__).parent / "app/data"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


class AgentRequest(BaseModel):
    task: str
    dataset_path: str


class AgentResponse(BaseModel):
    final_code: str
    execution_result: str
    iterations: int
    success: bool


def _validate_dataset_path(dataset_path_str: str) -> None:
    """
    Проверяет, что dataset_path:
    1. находится внутри UPLOAD_DIR (защита от path traversal)
    2. реально существует на диске
    Выбрасывает HTTPException при нарушении.
    """
    p = Path(dataset_path_str)
    # Относительные пути резолвим от корня ml-copilot/
    resolved = (Path(__file__).parent / p).resolve() if not p.is_absolute() else p.resolve()

    if not resolved.is_relative_to(UPLOAD_DIR.resolve()):
        raise HTTPException(
            status_code=400,
            detail=(
                "dataset_path должен находиться внутри app/data/. "
                "Используйте /api/upload-dataset для загрузки файлов."
            ),
        )
    if not resolved.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Файл датасета не найден: {dataset_path_str}",
        )


def _initial_state(task: str, dataset_path: str) -> dict:
    return {
        "task": task,
        "dataset_path": dataset_path,
        "messages": [],
        "rag_context": None,   # None = sentinel "ещё не вычислен"
        "current_code": "",
        "execution_result": "",
        "has_error": False,
        "iterations": 0,
    }


def _format_sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@app.post("/api/upload-dataset")
def upload_dataset(file: UploadFile = File(...)):
    """Загружает CSV-файл в app/data/ и возвращает путь для использования в run-copilot."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="Имя файла не передано")
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Принимаются только CSV-файлы (.csv)")

    safe_name = Path(file.filename).name  # защита от path traversal (../../etc)
    dest = UPLOAD_DIR / safe_name

    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)

    # Проверяем, что файл не бинарный (null-байты → не CSV)
    with dest.open("rb") as f:
        sample = f.read(4096)
    if b"\x00" in sample:
        dest.unlink(missing_ok=True)
        raise HTTPException(
            status_code=400,
            detail="Файл содержит бинарные данные и не является CSV",
        )

    return {"dataset_path": str(dest), "filename": safe_name}


@app.post("/api/run-copilot", response_model=AgentResponse)
def run_copilot(request: AgentRequest):
    """Синхронный запуск агента — ждёт финального результата."""
    _validate_dataset_path(request.dataset_path)  # 400/404 если путь невалиден или файл не найден

    print(f"--- [API] Получена задача: {request.task} ---")
    print(f"--- [API] Файл данных: {request.dataset_path} ---")
    try:
        final_state = agent_app.invoke(_initial_state(request.task, request.dataset_path))
        return AgentResponse(
            final_code=final_state.get("current_code", ""),
            execution_result=final_state.get("execution_result", ""),
            iterations=final_state.get("iterations", 0),
            success=not final_state.get("has_error", False),  # дефолт False = нет ошибки
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/run-copilot/stream")
def run_copilot_stream(task: str, dataset_path: str):
    """
    SSE-стриминг прогресса агента в реальном времени.
    Клиент: EventSource('/api/run-copilot/stream?task=...&dataset_path=...')
    """
    try:
        _validate_dataset_path(dataset_path)
    except HTTPException as e:
        # Для SSE нельзя вернуть HTTP-статус после установки соединения,
        # поэтому валидируем до открытия стрима
        raise e

    def event_generator():
        # Дефолт False — нет ошибки; обновляется патчами от executor_node
        tracked = {"current_code": "", "execution_result": "", "iterations": 0, "has_error": False}
        try:
            for chunk in agent_app.stream(_initial_state(task, dataset_path), stream_mode="updates"):
                for node_name, node_state in chunk.items():
                    for key in ("current_code", "execution_result", "iterations", "has_error"):
                        if key in node_state:
                            tracked[key] = node_state[key]

                    yield _format_sse("node_start", {"node": node_name})

                    if node_name == "coder" and node_state.get("current_code"):
                        yield _format_sse("code_generated", {
                            "code": node_state["current_code"],
                            "iteration": tracked["iterations"],
                        })

                    if node_name == "executor":
                        yield _format_sse("execution_result", {
                            "success": not node_state.get("has_error", False),
                            "output": node_state.get("execution_result", ""),
                            "iteration": tracked["iterations"],
                        })

        except Exception as e:
            yield _format_sse("error", {"detail": str(e)})
            return

        yield _format_sse("done", {
            "final_code": tracked["current_code"],
            "execution_result": tracked["execution_result"],
            "iterations": tracked["iterations"],
            "success": not tracked["has_error"],
        })

    return StreamingResponse(event_generator(), media_type="text/event-stream")


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
