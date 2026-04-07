from unittest.mock import MagicMock, patch

import pytest

from app.modules.rag import RAGModule


@pytest.fixture
def rag_module():
    with patch("app.modules.rag.LLMService") as MockLLM:
        instance = MockLLM.return_value
        instance.generate.return_value = "Resposta RAG simulada"
        module = RAGModule()
        yield module


@patch("app.modules.rag.VectorStoreService")
@patch("app.modules.rag.split_documents")
@patch("app.modules.rag.load_pdf")
@patch("app.modules.rag.detect_file_type", return_value="pdf")
def test_indexar_retorna_dict_ok(
    mock_detect, mock_load, mock_split, mock_vs, rag_module
):
    mock_load.return_value = [MagicMock()]
    mock_split.return_value = [MagicMock()] * 5

    resultado = rag_module.indexar("doc.pdf", "colecao_teste")

    assert resultado["status"] == "ok"
    assert resultado["chunks"] == 5
    assert resultado["collection"] == "colecao_teste"


@patch("app.modules.rag.VectorStoreService")
def test_processar_chama_retriever(mock_vs_cls, rag_module):
    mock_vs = mock_vs_cls.return_value
    mock_doc = MagicMock()
    mock_doc.page_content = "Conteúdo relevante do documento"
    mock_vs.similarity_search.return_value = [mock_doc]

    resposta = rag_module.processar("O que diz o documento?", collection_name="col1")

    mock_vs.similarity_search.assert_called_once()
    assert resposta == "Resposta RAG simulada"


@patch("app.modules.rag.VectorStoreService")
def test_listar_colecoes(mock_vs_cls, rag_module):
    mock_vs_cls.list_collections.return_value = ["col1", "col2"]

    colecoes = rag_module.listar_colecoes()

    assert isinstance(colecoes, list)
    assert "col1" in colecoes
    assert "col2" in colecoes
