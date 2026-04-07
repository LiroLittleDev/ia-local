import os
from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_core.documents import Document

from app.utils.logger import get_logger

logger = get_logger(__name__)


def load_pdf(path: str) -> list[Document]:
    logger.info(f"Carregando PDF: {path}")
    loader = PyPDFLoader(path)
    return loader.load()


def load_txt(path: str) -> list[Document]:
    logger.info(f"Carregando TXT: {path}")
    loader = TextLoader(path, encoding="utf-8")
    return loader.load()


def detect_file_type(path: str) -> str:
    ext = Path(path).suffix.lower()
    if ext == ".pdf":
        return "pdf"
    elif ext == ".txt":
        return "txt"
    else:
        raise ValueError(f"Tipo de arquivo não suportado: '{ext}'. Use PDF ou TXT.")


def save_upload(file_bytes: bytes, filename: str, dest_folder: str) -> str:
    os.makedirs(dest_folder, exist_ok=True)
    safe_name = Path(filename).name
    dest_path = os.path.join(dest_folder, safe_name)
    with open(dest_path, "wb") as f:
        f.write(file_bytes)
    logger.info(f"Arquivo salvo em: {dest_path}")
    return dest_path
