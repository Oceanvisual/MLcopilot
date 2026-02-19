import subprocess
import tempfile
import os
import sys

MAX_OUTPUT_LEN = 20_000  # символов — защита от verbose-кода с миллионами строк вывода


def _truncate(text: str, label: str = "вывод") -> str:
    if len(text) <= MAX_OUTPUT_LEN:
        return text
    return (
        text[:MAX_OUTPUT_LEN]
        + f"\n... [{label} обрезан: показано {MAX_OUTPUT_LEN} из {len(text)} символов]"
    )


def execute_python_code(code: str, timeout: int = 30) -> dict:
    """
    Выполняет Python-код в изолированном subprocess.
    Возвращает dict: {"success": bool, "output": str}.
    """
    fd, temp_file_path = tempfile.mkstemp(suffix=".py")

    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(code)

        # sys.executable гарантирует запуск в текущем venv
        proc = subprocess.Popen(
            [sys.executable, temp_file_path],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )

        try:
            stdout, stderr = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            # Явно убиваем процесс — иначе он остаётся жить в фоне
            proc.kill()
            proc.communicate()
            return {
                "success": False,
                "output": (
                    f"TimeoutError: Код выполнялся дольше {timeout} секунд "
                    "и был принудительно остановлен."
                ),
            }

        if proc.returncode != 0:
            return {"success": False, "output": _truncate(stderr.strip(), "stderr")}

        # stdout приоритетен; если пуст — возвращаем stderr (warnings)
        output = stdout.strip() or stderr.strip()
        return {"success": True, "output": _truncate(output, "stdout")}

    except Exception as e:
        return {
            "success": False,
            "output": f"SystemError: Произошла непредвиденная ошибка: {str(e)}",
        }
    finally:
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
