"""Verificar se o Ollama está rodando e listar modelos instalados."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import httpx

from app.config import settings


def main() -> None:
    print("=== Verificação do Ambiente ===\n")

    # 1. Checar Ollama
    print(f"URL do Ollama: {settings.OLLAMA_BASE_URL}")
    try:
        resp = httpx.get(f"{settings.OLLAMA_BASE_URL}/api/tags", timeout=5)
        if resp.status_code != 200:
            print("❌ Ollama respondeu com status inesperado:", resp.status_code)
            return
        print("✅ Ollama está rodando!\n")
    except Exception:
        print("❌ Não foi possível conectar ao Ollama.")
        print("   Execute: ollama serve\n")
        return

    # 2. Listar modelos
    data = resp.json()
    modelos = [m["name"] for m in data.get("models", [])]
    print("Modelos instalados:")
    if modelos:
        for m in modelos:
            print(f"  • {m}")
    else:
        print("  Nenhum modelo encontrado.")

    # 3. Verificar modelos configurados
    print()
    llm = settings.LLM_MODEL
    embed = settings.EMBED_MODEL

    llm_ok = any(llm in m for m in modelos)
    embed_ok = any(embed in m for m in modelos)

    if llm_ok:
        print(f"✅ Modelo LLM '{llm}' está disponível.")
    else:
        print(f"⚠️  Modelo LLM '{llm}' NÃO encontrado. Execute: ollama pull {llm}")

    if embed_ok:
        print(f"✅ Modelo de Embeddings '{embed}' está disponível.")
    else:
        print(f"⚠️  Modelo de Embeddings '{embed}' NÃO encontrado. Execute: ollama pull {embed}")

    print("\n=== Verificação concluída ===")


if __name__ == "__main__":
    main()
