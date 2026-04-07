"""Indexar um documento na base vetorial via CLI."""
import argparse
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.modules.rag import RAGModule
from app.utils.logger import get_logger

logger = get_logger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(description="Indexar documento no vectorstore")
    parser.add_argument("--file", required=True, help="Caminho do arquivo PDF ou TXT")
    parser.add_argument("--collection", required=True, help="Nome da coleção")
    args = parser.parse_args()

    if not os.path.isfile(args.file):
        print(f"Erro: arquivo não encontrado — {args.file}")
        sys.exit(1)

    rag = RAGModule()
    print(f"Indexando '{args.file}' na coleção '{args.collection}'...")
    resultado = rag.indexar(args.file, args.collection)

    if resultado.get("status") == "ok":
        print(f"Sucesso! {resultado['chunks']} chunks indexados na coleção '{resultado['collection']}'.")
    else:
        print(f"Erro: {resultado.get('mensagem', 'desconhecido')}")
        sys.exit(1)


if __name__ == "__main__":
    main()
