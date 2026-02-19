import os
import re
from typing import Dict, Any
from dotenv import load_dotenv

from langchain_core.messages import SystemMessage, HumanMessage
from langchain_gigachat.chat_models import GigaChat

from app.agent.state import AgentState
from app.tools.executor import execute_python_code
from app.tools.rag import get_relevant_docs

load_dotenv()

llm = GigaChat(
    credentials=os.getenv("GIGACHAT_CREDENTIALS"),
    model="GigaChat",
    verify_ssl_certs=False,
)


def extract_code(text: str) -> str:
    """Вытаскивает чистый код из ответа LLM (блок ```python ... ```)."""
    match = re.search(r"```python\n(.*?)\n```", text, re.DOTALL)
    if match:
        return match.group(1).strip()
    return text.strip()


def coder_node(state: AgentState) -> Dict[str, Any]:
    """Узел генерации и исправления кода."""
    print("--- [NODE: CODER] Думаю и пишу код... ---")

    # RAG: вычисляем один раз и кешируем в state — при коррекциях не пересчитываем
    rag_context = state.get("rag_context") or get_relevant_docs(state["task"])
    rag_section = f"\n\nСправочная документация:\n{rag_context}" if rag_context else ""

    # Единственный SystemMessage — GigaChat требует ровно один и первым в списке
    system_prompt = SystemMessage(content=(
        "Ты — Autonomous ML Copilot, опытный Data Scientist и Python-разработчик.\n"
        "Твоя задача — писать чистый, рабочий код для анализа данных (pandas) и машинного обучения (scikit-learn).\n"
        "Тебе предоставят задачу и путь к файлу.\n"
        "Выводи ТОЛЬКО Python-код внутри блока ```python ... ```. Не пиши никаких пояснений, только код.\n"
        "Если строишь графики, сохраняй их в файл, а не вызывай plt.show()."
        + rag_section
    ))

    messages = [system_prompt]

    if not state.get("has_error"):
        # Первая итерация — пишем код с нуля
        prompt = (
            f"Задача: {state['task']}\n"
            f"Путь к данным: {state['dataset_path']}\n"
            f"Напиши скрипт."
        )
    else:
        # Self-Correction loop — передаём полный контекст: задачу + предыдущий код + ошибку
        prompt = (
            f"Задача: {state['task']}\n"
            f"Путь к данным: {state['dataset_path']}\n\n"
            f"Твой предыдущий код упал с ошибкой.\n"
            f"Вот код, который ты написал:\n```python\n{state['current_code']}\n```\n\n"
            f"Вот ошибка консоли:\n{state['execution_result']}\n\n"
            f"Исправь ошибку и выдай полный обновленный скрипт."
        )

    messages.append(HumanMessage(content=prompt))

    response = llm.invoke(messages)
    clean_code = extract_code(response.content)

    return {
        "current_code": clean_code,
        "rag_context": rag_context,  # кешируем, чтобы не пересчитывать на следующих итерациях
    }


def executor_node(state: AgentState) -> Dict[str, Any]:
    """Узел выполнения сгенерированного кода в subprocess-песочнице."""
    print("--- [NODE: EXECUTOR] Запускаю код в песочнице... ---")

    code = state["current_code"]
    iterations = state.get("iterations", 0)

    result = execute_python_code(code)

    if result["success"]:
        print("--- [УСПЕХ] Код отработал без ошибок ---")
        return {
            "execution_result": result["output"],
            "has_error": False,
        }
    else:
        print(f"--- [ОШИБКА] Код упал (итерация {iterations + 1}) ---")
        return {
            "execution_result": result["output"],
            "has_error": True,
            "iterations": iterations + 1,
        }
