"""Apagar todos os dados do vectorstore."""
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config import settings


def main() -> None:
    db_path = settings.VECTORDB_PATH
    if not os.path.exists(db_path):
        print("Nenhum banco vetorial encontrado.")
        return

    resposta = input(
        f"Tem certeza que deseja apagar TODO o conteúdo de '{db_path}'? (s/N): "
    ).strip().lower()

    if resposta != "s":
        print("Operação cancelada.")
        return

    shutil.rmtree(db_path)
    os.makedirs(db_path, exist_ok=True)
    print(f"Banco vetorial em '{db_path}' apagado com sucesso.")


if __name__ == "__main__":
    main()
