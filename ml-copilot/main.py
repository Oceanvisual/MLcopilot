from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import uvicorn
import json
import shutil
from pathlib import Path

# Импортируем наш скомпилированный граф агента
from app.agent.graph import agent_app

app = FastAPI(
    title="Autonomous ML Copilot API",
    description="API для запуска AI-агента, который пишет и выполняет Python-код для анализа данных.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Схемы данных (Pydantic Models)
class AgentRequest(BaseModel):
    task: str
    dataset_path: str

class AgentResponse(BaseModel):
    final_code: str
    execution_result: str
    iterations: int
    success: bool


def _initial_state(task: str, dataset_path: str) -> dict:
    return {
        "task": task,
        "dataset_path": dataset_path,
        "messages": [],
        "rag_context": "",
        "current_code": "",
        "execution_result": "",
        "has_error": False,
        "iterations": 0,
    }


def _format_sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


UPLOAD_DIR = Path("app/data")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@app.post("/api/upload-dataset")
def upload_dataset(file: UploadFile = File(...)):
    """Загружает CSV-файл в app/data/ и возвращает путь для использования в run-copilot."""
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Принимаются только CSV-файлы")
    dest = UPLOAD_DIR / Path(file.filename).name  # .name убирает directory components (защита от path traversal)
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)
    return {"dataset_path": str(dest), "filename": file.filename}


@app.post("/api/run-copilot", response_model=AgentResponse)
def run_copilot(request: AgentRequest):
    """Синхронный запуск агента — ждёт финального результата."""
    print(f"--- [API] Получена задача: {request.task} ---")
    print(f"--- [API] Файл данных: {request.dataset_path} ---")

    try:
        final_state = agent_app.invoke(_initial_state(request.task, request.dataset_path))
        return AgentResponse(
            final_code=final_state.get("current_code", ""),
            execution_result=final_state.get("execution_result", ""),
            iterations=final_state.get("iterations", 0),
            success=not final_state.get("has_error", True),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/run-copilot/stream")
def run_copilot_stream(task: str, dataset_path: str):
    """
    SSE-стриминг прогресса агента в реальном времени.
    Клиент: EventSource('/api/run-copilot/stream?task=...&dataset_path=...')
    """
    def event_generator():
        # Накапливаем поля, которые нужны для done-события
        tracked = {"current_code": "", "execution_result": "", "iterations": 0, "has_error": True}
        try:
            # stream_mode="updates": каждый chunk — dict {node_name: state_patch}
            for chunk in agent_app.stream(_initial_state(task, dataset_path), stream_mode="updates"):
                for node_name, node_state in chunk.items():
                    # Обновляем только скалярные поля (messages пропускаем — там reducer)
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
                            "success": not node_state.get("has_error", True),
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
