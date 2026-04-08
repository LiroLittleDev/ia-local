"""
Módulo de pesquisa profunda (Deep Research).

Recebe um tema, gera sub-perguntas automaticamente, busca na web
iterativamente, extrai fatos e retorna progresso via generator
para streaming SSE em tempo real.
"""

import json
import re
import time

from app.services.llm_service import LLMService
from app.services.memory import MemoryService
from app.services.web_search import WebSearchService
from app.utils.logger import get_logger

logger = get_logger(__name__)

GENERATE_QUERIES_PROMPT = """Você é um pesquisador. Dado o tema abaixo, gere {count} perguntas de busca
variadas para pesquisar na internet e aprender o máximo possível sobre o assunto.
Cada pergunta deve explorar um ângulo diferente (definição, exemplos, dados, opiniões, aplicações, etc).

Tema: {topic}

Responda APENAS com um JSON array de strings, sem explicação:
["primeira busca", "segunda busca", ...]"""

EXTRACT_FACTS_PROMPT = """Analise os resultados de busca abaixo sobre o tema dado.
Extraia fatos concretos, dados objetivos e informações relevantes.
Seja conciso. Retorne um JSON array de strings (máximo 5 fatos por rodada).

Tema: {topic}
Subtema pesquisado: {query}

Resultados:
{results}

JSON (apenas a lista):"""

SUMMARIZE_PROMPT = """Você pesquisou extensivamente sobre o tema abaixo e aprendeu os seguintes fatos.
Faça um resumo organizado de tudo que foi aprendido, em português do Brasil.
Use tópicos e sub-tópicos. Seja detalhado mas objetivo.

Tema: {topic}

Fatos aprendidos:
{facts}

Resumo completo:"""


# Controle de sessões ativas de pesquisa
_active_researches: dict[str, bool] = {}


def stop_research(research_id: str) -> None:
    """Para uma pesquisa em andamento."""
    _active_researches[research_id] = False
    logger.info(f"Pesquisa {research_id} marcada para parar")


def is_research_active(research_id: str) -> bool:
    return _active_researches.get(research_id, False)


def deep_research(topic: str, research_id: str, max_rounds: int = 10):
    """
    Generator que executa pesquisa profunda iterativa.
    Yields dicts com eventos de progresso para SSE.
    """
    llm = LLMService()
    search = WebSearchService()
    memory = MemoryService()

    _active_researches[research_id] = True
    all_facts = []
    searched_queries = set()
    round_num = 0

    try:
        yield {"event": "start", "data": {"topic": topic, "research_id": research_id}}

        # Gerar perguntas de pesquisa
        yield {"event": "status", "data": {"message": "Gerando perguntas de pesquisa..."}}

        try:
            raw = llm.generate(GENERATE_QUERIES_PROMPT.format(topic=topic, count=max_rounds))
            # Usar regex greedy para capturar o array JSON completo
            match = re.search(r"\[[\s\S]*\]", raw)
            if match:
                queries = json.loads(match.group(0))
            else:
                queries = [topic]
        except Exception as e:
            logger.error(f"Erro ao gerar queries: {e}")
            queries = [topic, f"o que é {topic}", f"{topic} exemplos", f"{topic} como funciona"]

        queries = [q for q in queries if isinstance(q, str) and q.strip()][:max_rounds]
        logger.info(f"[RESEARCH {research_id}] {len(queries)} queries geradas: {queries}")

        yield {
            "event": "queries",
            "data": {"queries": queries, "total": len(queries)},
        }

        for query in queries:
            if not _active_researches.get(research_id, False):
                yield {"event": "stopped", "data": {"message": "Pesquisa interrompida pelo usuário"}}
                break

            round_num += 1
            if query.lower().strip() in searched_queries:
                logger.info(f"[RESEARCH {research_id}] Query duplicada, pulando: '{query[:60]}'")
                continue
            searched_queries.add(query.lower().strip())

            yield {
                "event": "searching",
                "data": {"round": round_num, "total": len(queries), "query": query},
            }

            try:
                # Buscar na web
                results = search.search(query, max_results=5)
                if not results:
                    yield {"event": "no_results", "data": {"query": query}}
                    continue

                yield {
                    "event": "found",
                    "data": {"query": query, "count": len(results)},
                }

                # Extrair fatos
                snippets = "\n".join(
                    f"- {r['title']}: {r['snippet']}" for r in results
                )

                try:
                    raw = llm.generate(EXTRACT_FACTS_PROMPT.format(
                        topic=topic, query=query, results=snippets[:3000]
                    ))
                    match = re.search(r"\[[\s\S]*\]", raw)
                    if match:
                        facts = json.loads(match.group(0))
                        facts = [f for f in facts if isinstance(f, str) and f.strip()]
                    else:
                        facts = []
                except Exception as e:
                    logger.warning(f"[RESEARCH {research_id}] Erro ao extrair fatos da rodada {round_num}: {e}")
                    facts = []

                # Salvar fatos na memória e acumular
                new_facts = []
                for fact in facts[:5]:
                    fact = fact.strip()
                    if fact and fact not in all_facts:
                        all_facts.append(fact)
                        try:
                            memory.add_fact(fact, category="research")
                        except Exception as e:
                            logger.warning(f"[RESEARCH {research_id}] Erro ao salvar fato: {e}")
                        new_facts.append(fact)

                if new_facts:
                    yield {
                        "event": "learned",
                        "data": {
                            "query": query,
                            "facts": new_facts,
                            "total_facts": len(all_facts),
                        },
                    }

                logger.info(f"[RESEARCH {research_id}] Rodada {round_num}/{len(queries)} concluída — {len(new_facts)} novos fatos")

            except Exception as e:
                logger.error(f"[RESEARCH {research_id}] Erro na rodada {round_num}: {e}", exc_info=True)
                yield {"event": "status", "data": {"message": f"⚠️ Erro na rodada {round_num}, continuando..."}}

            # Pequena pausa para não sobrecarregar
            time.sleep(0.5)

        # Gerar resumo final se houver fatos
        if all_facts and _active_researches.get(research_id, False):
            yield {"event": "status", "data": {"message": "Gerando resumo final..."}}
            try:
                facts_text = "\n".join(f"- {f}" for f in all_facts)
                summary = llm.generate(SUMMARIZE_PROMPT.format(
                    topic=topic, facts=facts_text
                ))
                memory.add_summary(research_id, f"Pesquisa profunda: {topic}", [topic])
                yield {"event": "summary", "data": {"summary": summary}}
            except Exception as e:
                logger.error(f"[RESEARCH {research_id}] Erro ao gerar resumo: {e}")
                yield {"event": "summary", "data": {"summary": "\n".join(f"• {f}" for f in all_facts)}}

    except GeneratorExit:
        logger.warning(f"[RESEARCH {research_id}] Generator fechado (cliente desconectou)")
        _active_researches.pop(research_id, None)
        return
    except Exception as e:
        logger.error(f"[RESEARCH {research_id}] ERRO FATAL: {e}", exc_info=True)
        yield {"event": "error", "data": {"message": f"Erro na pesquisa: {str(e)}"}}
    finally:
        _active_researches.pop(research_id, None)
        logger.info(f"[RESEARCH {research_id}] Finalizada — {len(all_facts)} fatos, {round_num} rodadas")

    yield {
        "event": "done",
        "data": {
            "total_facts": len(all_facts),
            "rounds": round_num,
            "topic": topic,
        },
    }
