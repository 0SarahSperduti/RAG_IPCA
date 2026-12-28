"""
Confere que o embedding ONNX padrão do ChromaDB funciona com as versões instaladas.
Precisa baixar o modelo (cerca de 80 MB) uma vez; sem internet, o teste é pulado.
"""

import pytest
from chromadb.utils.embedding_functions import DefaultEmbeddingFunction


def test_embedding_padrao_gera_vetor_de_384_dimensoes():
    funcao = DefaultEmbeddingFunction()
    try:
        vetores = funcao(["IPCA acumulado em 12 meses segundo o IBGE"])
    except (OSError, ConnectionError) as exc:
        pytest.skip(f"sem acesso ao modelo de embeddings: {exc}")
    assert len(vetores) == 1 and len(vetores[0]) == 384
