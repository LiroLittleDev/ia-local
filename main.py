import sys
import uvicorn

from app.config import settings
from app.router import AIRouter
from app.utils.logger import get_logger

logger = get_logger(__name__)

MENU = """
╔═══════════════════════════════╗
║      IA Local — Menu          ║
╠═══════════════════════════════╣
║ 1. Chat Geral                 ║
║ 2. Especialista (RAG)         ║
║ 3. Conversa por Voz           ║
║ 4. Indexar Documento          ║
║ 5. Iniciar API (FastAPI)      ║
║ 6. Status do Sistema          ║
║ 0. Sair                       ║
╚═══════════════════════════════╝
"""


def modo_chat(router: AIRouter) -> None:
    router.set_modo("chat")
    print("\n--- Modo Chat Geral (digite 'sair' para voltar) ---\n")
    while True:
        entrada = input("Você: ").strip()
        if entrada.lower() == "sair":
            break
        if not entrada:
            continue
        resposta = router.processar(entrada)
        print(f"\nIA: {resposta}\n")


def modo_rag(router: AIRouter) -> None:
    router.set_modo("rag")
    collection = input("Nome da coleção RAG: ").strip()
    if not collection:
        print("Nome da coleção é obrigatório.")
        return
    print(f"\n--- Modo RAG — Coleção: {collection} (digite 'sair' para voltar) ---\n")
    while True:
        entrada = input("Pergunta: ").strip()
        if entrada.lower() == "sair":
            break
        if not entrada:
            continue
        resposta = router.processar(entrada, collection_name=collection)
        print(f"\nIA: {resposta}\n")


def modo_voz(router: AIRouter) -> None:
    router.set_modo("voice")
    print("\n--- Modo Voz (digite 'sair' para voltar) ---")
    while True:
        print("\n1. Falar pelo microfone")
        print("2. Digitar texto para ouvir resposta")
        print("0. Voltar")
        opcao = input("Opção: ").strip()
        if opcao == "0":
            break
        elif opcao == "1":
            duracao = input("Duração da gravação em segundos (padrão 5): ").strip()
            duracao = int(duracao) if duracao.isdigit() else 5
            resposta = router.processar(usar_microfone=True, duracao=duracao)
            print(f"\nIA: {resposta}\n")
        elif opcao == "2":
            texto = input("Texto: ").strip()
            if texto:
                resposta = router.processar(texto)
                print(f"\nIA: {resposta}\n")


def indexar_documento(router: AIRouter) -> None:
    file_path = input("Caminho do arquivo (PDF ou TXT): ").strip()
    collection = input("Nome da coleção: ").strip()
    if not file_path or not collection:
        print("Caminho e nome da coleção são obrigatórios.")
        return
    print("Indexando...")
    resultado = router.rag.indexar(file_path, collection)
    print(f"Resultado: {resultado}")


def iniciar_api() -> None:
    print(f"\nIniciando API em http://{settings.API_HOST}:{settings.API_PORT}")
    print("Pressione Ctrl+C para parar.\n")
    uvicorn.run(
        "app.api.server:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=True,
        reload_includes=["app/**/*.py"],
        reload_excludes=["data/**", "models/**", "*.wav", "*.mp3", "*.json"],
    )


def mostrar_status(router: AIRouter) -> None:
    status = router.get_status()
    print("\n--- Status do Sistema ---")
    print(f"  Modo atual:          {status['modo_atual']}")
    print(f"  Ollama disponível:   {'Sim' if status['ollama_disponivel'] else 'Não'}")
    print(f"  Módulos carregados:  {', '.join(status['modulos_carregados']) or 'Nenhum'}")
    print(f"  Modelo LLM:          {settings.LLM_MODEL}")
    print(f"  Modelo Embeddings:   {settings.EMBED_MODEL}")
    print()


def main() -> None:
    router = AIRouter()

    while True:
        print(MENU)
        opcao = input("Escolha uma opção: ").strip()

        if opcao == "1":
            modo_chat(router)
        elif opcao == "2":
            modo_rag(router)
        elif opcao == "3":
            modo_voz(router)
        elif opcao == "4":
            indexar_documento(router)
        elif opcao == "5":
            iniciar_api()
        elif opcao == "6":
            mostrar_status(router)
        elif opcao == "0":
            print("Até logo!")
            sys.exit(0)
        else:
            print("Opção inválida. Tente novamente.")


if __name__ == "__main__":
    main()
