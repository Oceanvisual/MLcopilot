import os
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

CHROMA_DIR = str(Path(__file__).parent.parent.parent / "chroma_db")

_vectorstore = None


def _load_vectorstore():
    global _vectorstore
    if _vectorstore is not None:
        return _vectorstore
    try:
        from langchain_community.vectorstores import Chroma
        from langchain_community.embeddings import HuggingFaceEmbeddings

        embeddings = HuggingFaceEmbeddings(
            model_name="all-MiniLM-L6-v2",
            model_kwargs={"device": "cpu"},
        )
        _vectorstore = Chroma(
            persist_directory=CHROMA_DIR,
            embedding_function=embeddings,
        )
        return _vectorstore
    except Exception as e:
        logger.warning(f"RAG: не удалось загрузить vectorstore — {e}. Продолжаю без RAG.")
        return None


def get_relevant_docs(query: str, k: int = 3) -> str:
    """
    Возвращает строку с релевантными фрагментами документации для query.
    При любой ошибке возвращает пустую строку (graceful degradation).
    """
    db = _load_vectorstore()
    if db is None:
        return ""
    try:
        docs = db.similarity_search(query, k=k)
        if not docs:
            return ""
        return "\n\n".join(d.page_content for d in docs)
    except Exception as e:
        logger.warning(f"RAG: ошибка поиска — {e}")
        return ""
