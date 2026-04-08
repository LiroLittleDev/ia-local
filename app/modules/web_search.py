"""
Módulo de busca na web com aprendizado.

Busca informações no DuckDuckGo, usa o LLM para sintetizar
os resultados em uma resposta coerente e salva os aprendizados
na memória persistente para uso futuro offline.
"""

from app.modules.base_module import BaseModule
from app.services.llm_service import LLMService
from app.services.memory import MemoryService
from app.services.web_search import WebSearchService
from app.utils.logger import get_logger

logger = get_logger(__name__)

WEB_SYNTHESIS_PROMPT = """Você é um assistente que recebeu resultados de busca na web sobre o seguinte tema.
Sintetize as informações de forma clara, objetiva e útil em português do Brasil.
Cite as fontes quando relevante. Não invente informações além do que está nos resultados.

Pergunta do usuário: {question}

{web_results}

Resposta sintetizada:"""

LEARN_FROM_WEB_PROMPT = """Analise os resultados de busca abaixo e extraia APENAS fatos importantes e concretos
que merecem ser lembrados para uso futuro. Responda com uma lista JSON de strings, uma por fato.
Seja conciso. Máximo 5 fatos. Se não houver nada relevante para guardar, retorne [].

Tema: {query}
Resultados: {snippets}

JSON (apenas a lista, sem explicação):"""


class WebSearchModule(BaseModule):
    def __init__(self) -> None:
        self._llm = LLMService()
        self._search = WebSearchService()
        self._memory = MemoryService()
        logger.info("WebSearchModule inicializado")

    @property
    def name(self) -> str:
        return "web_search"

    def processar(self, entrada: str, **kwargs) -> str:
        max_results: int = kwargs.get("max_results", 5)
        save_to_memory: bool = kwargs.get("save_to_memory", True)
        entrada = self.pre_processar(entrada)

        # Buscar na web
        results = self._search.search(entrada, max_results=max_results)
        if not results:
            return (
                "Não foi possível buscar na web no momento. "
                "Verifique sua conexão com a internet."
            )

        # Sintetizar com o LLM
        web_context = self._search.format_results(results)
        prompt = WEB_SYNTHESIS_PROMPT.format(
            question=entrada, web_results=web_context
        )

        try:
            resposta = self._llm.generate(prompt)
        except Exception as e:
            logger.error(f"Erro ao sintetizar resultados web: {e}")
            # Fallback: retornar snippets brutos
            return "Resultados encontrados:\n\n" + "\n\n".join(
                f"**{r['title']}**\n{r['snippet']}\n{r['url']}"
                for r in results
            )

        # Aprender com os resultados e salvar na memória
        if save_to_memory:
            self._learn_from_results(entrada, results)

        return resposta

    def _learn_from_results(
        self, query: str, results: list[dict]
    ) -> None:
        """Extrai fatos importantes dos resultados e salva na memória."""
        snippets = " | ".join(
            r["snippet"][:200] for r in results if r.get("snippet")
        )
        if not snippets:
            return

        prompt = LEARN_FROM_WEB_PROMPT.format(
            query=query, snippets=snippets[:2000]
        )
        try:
            import json, re
            raw = self._llm.generate(prompt)

            # Tentar extrair JSON
            match = re.search(r"\[[\s\S]*\]", raw)
            if match:
                facts = json.loads(match.group(0))
                if isinstance(facts, list):
                    saved = 0
                    for fact in facts[:5]:
                        if isinstance(fact, str) and fact.strip():
                            self._memory.add_fact(
                                fact.strip(),
                                category="web"
                            )
                            saved += 1
                    if saved:
                        logger.info(
                            f"Salvos {saved} fatos da busca web sobre: '{query[:60]}'"
                        )
        except Exception as e:
            logger.warning(f"Não foi possível extrair fatos da busca: {e}")

    def get_cached_searches(self) -> dict:
        return self._search.get_cache_stats()

    def clear_cache(self) -> None:
        self._search.clear_cache()
