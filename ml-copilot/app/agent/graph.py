from langgraph.graph import StateGraph, START, END

# Импортируем нашу схему состояния и узлы
from app.agent.state import AgentState
from app.agent.nodes import coder_node, executor_node

# Максимальное количество попыток исправить код
MAX_RETRIES = 10

def should_continue(state: AgentState) -> str:
    """
    Функция маршрутизации (Router). 
    Определяет, куда граф пойдет после выполнения кода в песочнице.
    """
    has_error = state.get("has_error", False)
    iterations = state.get("iterations", 0)
    
    # Если есть ошибка и мы не превысили лимит попыток — идем на круг исправления
    if has_error and iterations < MAX_RETRIES:
        print(f"--- [РОУТЕР] Найдена ошибка. Возвращаю в узел CODER. Попытка {iterations + 1}/{MAX_RETRIES} ---")
        return "coder"
    
    # Если код выполнился успешно
    if not has_error:
        print("--- [РОУТЕР] Код успешно выполнен. Завершаю работу. ---")
        return END
    
    # Если мы исчерпали все попытки, но код всё еще падает
    print(f"--- [РОУТЕР] Достигнут лимит попыток ({MAX_RETRIES}). Прерываю цикл. ---")
    return END

# Инициализируем граф с нашим классом состояния
workflow = StateGraph(AgentState)

# Добавляем узлы в граф
workflow.add_node("coder", coder_node)
workflow.add_node("executor", executor_node)

# Определяем стартовую точку: Граф всегда начинает с генерации кода
workflow.add_edge(START, "coder")

# После того как код написан, он ВСЕГДА идет в песочницу на выполнение
workflow.add_edge("coder", "executor")

# А вот после песочницы мы используем условную маршрутизацию
workflow.add_conditional_edges(
    "executor",
    should_continue,
    {
        # Ключи — это то, что возвращает should_continue
        # Значения — это названия узлов, куда реально пойдет граф
        "coder": "coder",
        END: END
    }
)

# Компилируем граф в исполняемое приложение (Runnable)
agent_app = workflow.compile()