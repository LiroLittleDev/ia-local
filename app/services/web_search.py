"""
Serviço de busca na web via DuckDuckGo (sem necessidade de API key).

Faz buscas, extrai resumos dos resultados e armazena os aprendizados
na memória persistente para uso futuro, evitando buscas repetidas.
"""

import hashlib
import json
import os
from datetime import datetime

from app.utils.logger import get_logger

logger = get_logger(__name__)


class WebSearchService:
    def __init__(self, cache_path: str = "./data/memory/web_cache.json") -> None:
        self._cache_path = cache_path
        self._cache: dict = self._load_cache()
        os.makedirs(os.path.dirname(cache_path), exist_ok=True)

    def _load_cache(self) -> dict:
        os.makedirs(os.path.dirname(self._cache_path), exist_ok=True)
        if os.path.exists(self._cache_path):
            try:
                with open(self._cache_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {}

    def _save_cache(self) -> None:
        with open(self._cache_path, "w", encoding="utf-8") as f:
            json.dump(self._cache, f, ensure_ascii=False, indent=2)

    def _cache_key(self, query: str) -> str:
        return hashlib.md5(query.lower().strip().encode()).hexdigest()[:12]

    def search(self, query: str, max_results: int = 5) -> list[dict]:
        """Busca no DuckDuckGo com cache local."""
        key = self._cache_key(query)

        # Verificar cache (válido por 24h)
        if key in self._cache:
            cached = self._cache[key]
            age_hours = (
                datetime.now().timestamp() - cached.get("timestamp", 0)
            ) / 3600
            if age_hours < 24:
                logger.info(f"Resultado do cache para: '{query[:60]}'")
                return cached["results"]

        try:
            from ddgs import DDGS
            logger.info(f"Buscando na web: '{query[:60]}'")
            results = []
            with DDGS() as ddgs:
                for r in ddgs.text(query, max_results=max_results, region="br-pt"):
                    results.append({
                        "title": r.get("title", ""),
                        "url": r.get("href", ""),
                        "snippet": r.get("body", ""),
                    })

            # Salvar no cache (somente se houver resultados)
            if results:
                self._cache[key] = {
                    "query": query,
                    "results": results,
                    "timestamp": datetime.now().timestamp(),
                }
                self._save_cache()
            logger.info(f"{len(results)} resultados encontrados e cacheados")
            return results

        except Exception as e:
            logger.error(f"Erro na busca web: {e}")
            return []

    def format_results(self, results: list[dict]) -> str:
        """Formata resultados para injeção no prompt."""
        if not results:
            return ""
        lines = ["RESULTADOS DA WEB:"]
        for i, r in enumerate(results, 1):
            lines.append(f"{i}. {r['title']}")
            lines.append(f"   {r['snippet']}")
            lines.append(f"   Fonte: {r['url']}")
        return "\n".join(lines)

    def get_cache_stats(self) -> dict:
        return {
            "total_cached": len(self._cache),
            "cache_file": os.path.abspath(self._cache_path),
        }

    def clear_cache(self) -> None:
        self._cache = {}
        self._save_cache()
        logger.info("Cache de busca web limpo")
